#!/usr/bin/env python3
"""Deterministic single-writer state engine for researching-assistant.

Handles onboarding, Handoff Spec v1.0/v1.1 ingestion, tool lookup,
FSRS-inspired spaced concept review, and bilingual 72-hour progress digests.

Digest safety model (v1.1):
- Digests are built only with the researcher's explicit, recorded consent
  and can be paused/resumed at any time.
- ``build-3day-digest`` never advances any cursor. It stores the digest and
  returns a ``digest_id``; cursors advance only via ``confirm-digest-sent``
  after the caller has actually delivered the email, per recipient.

Standard library only.
"""

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

DEFAULT_WORKSPACE = Path("researcher_workspace")
SKILL_ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = SKILL_ROOT / "references" / "tools" / "tools_catalog.json"
SCHEMA_PATH = SKILL_ROOT / "schemas" / "global_profile.schema.json"
SKILL_MD_PATH = SKILL_ROOT / "SKILL.md"

SUPPORTED_SPEC_VERSIONS = {"1.0", "1.1"}
HANDOFF_REQUIRED_KEYS = [
    "spec_version", "project_id", "project_title", "study_type",
    "primary_guideline", "guideline_url", "assigned_researcher_slot",
    "credit_roles", "recommended_tools", "total_tasks",
]
ZERO_GHOSTWRITING_MARKER = "zero-ghostwriting"
TOOL_LEVELS = {"not_started", "learning", "intermediate", "proficient"}


# ---------------------------------------------------------------- utilities

def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def today_str() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def is_valid_email(value) -> bool:
    return bool(value and isinstance(value, str)
                and re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value.strip()))


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def project_slug(project_id: str) -> str:
    return re.sub(r"[^\w-]+", "_", str(project_id), flags=re.UNICODE).strip("_") or "project"


def emit(payload) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def load_profile(ws: Path) -> dict:
    profile = load_json(ws / "global_profile.json")
    if not profile:
        raise FileNotFoundError(
            "global_profile.json not found. Run init-profile first.")
    return profile


def digest_consent(profile: dict) -> dict:
    """Consent record; profiles created before v1.1 have none, which means
    consent was never recorded and digests must not be built."""
    consent = profile.get("digest_consent")
    if not isinstance(consent, dict):
        return {"granted": False, "granted_at": None,
                "recipient_scope": "per_project_or_default", "paused": False}
    consent.setdefault("granted", False)
    consent.setdefault("paused", False)
    return consent


# ------------------------------------------------------- frontmatter parsing

def _split_flow_list(inner: str) -> list:
    """Split a YAML flow list body on commas that are outside quotes."""
    items, buf, in_str, escape = [], [], False, False
    for ch in inner:
        if escape:
            buf.append(ch)
            escape = False
        elif ch == "\\" and in_str:
            buf.append(ch)
            escape = True
        elif ch == '"':
            buf.append(ch)
            in_str = not in_str
        elif ch == "," and not in_str:
            items.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    if buf and "".join(buf).strip():
        items.append("".join(buf).strip())
    parsed = []
    for item in items:
        if item.startswith('"') and item.endswith('"'):
            try:
                parsed.append(json.loads(item))
                continue
            except json.JSONDecodeError:
                pass
        parsed.append(item.strip('"').strip("'"))
    return parsed


def parse_simple_yaml_frontmatter(md_text: str) -> tuple:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", md_text, re.DOTALL)
    if not m:
        raise ValueError("Missing YAML frontmatter delimited by ---")
    raw_yaml, body = m.group(1), m.group(2)
    meta = {}
    for line in raw_yaml.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key, value = key.strip(), value.strip()
        if value.startswith("[") and value.endswith("]"):
            meta[key] = _split_flow_list(value[1:-1].strip())
        elif value.startswith('"') and value.endswith('"'):
            try:
                meta[key] = json.loads(value)
            except json.JSONDecodeError:
                meta[key] = value.strip('"')
        elif value.isdigit():
            meta[key] = int(value)
        else:
            meta[key] = value.strip('"').strip("'")
    return meta, body


_TASK_FIELD_LABELS = {
    "phase": "phase",
    "depends on": "depends_on",
    "dod": "dod",
    "suggested tools": "suggested_tools",
    "deadline": "deadline",
}


def parse_handoff_tasks(body: str) -> list:
    """Parse ``## T-01 | Title`` sections with their metadata bullets."""
    tasks = []
    sections = re.split(r"^##\s+(T-\d+)\s*\|\s*(.+)$", body, flags=re.MULTILINE)
    # sections: [prelude, tid, title, content, tid, title, content, ...]
    for i in range(1, len(sections) - 2, 3):
        tid, title, content = sections[i].strip(), sections[i + 1].strip(), sections[i + 2]
        task = {"task_id": tid, "title": title, "phase": None, "depends_on": [],
                "dod": None, "suggested_tools": [], "deadline": None,
                "status": "pending", "dod_verified": False}
        for line in content.splitlines():
            fm = re.match(r"^\s*-\s+\*\*(.+?):\*\*\s*(.*)$", line)
            if not fm:
                continue
            field = _TASK_FIELD_LABELS.get(fm.group(1).strip().lower())
            if not field:
                continue
            raw = fm.group(2).strip()
            if field == "depends_on":
                task[field] = [] if raw in ("", "None", "N/A") else [
                    d.strip() for d in raw.split(",") if d.strip()]
            elif field == "suggested_tools":
                task[field] = [] if raw in ("", "None", "N/A") else [
                    t.strip() for t in raw.split(",") if t.strip()]
            else:
                task[field] = raw or None
        tasks.append(task)
    return tasks


def computed_progress(state: dict) -> float:
    tasks = [t for t in state.get("tasks", []) if t.get("status") != "removed"]
    if not tasks:
        return state.get("retro_progress_score", 0.0)
    done = sum(1 for t in tasks if t.get("status") == "completed")
    return round(done / len(tasks), 3)


def refresh_rolling_summary(ws: Path, profile: dict, state: dict) -> None:
    proj_dir = ws / "projects" / project_slug(state["project_id"])
    eff_email = state.get("report_email") or profile.get("report_email", "")
    current = next((t for t in state.get("tasks", [])
                    if t["task_id"] == state.get("current_task_id")), None)
    current_line = state.get("current_task_id") or "-"
    if current:
        current_line += f" | {current['title']}"
        if current.get("deadline"):
            current_line += f" | Deadline: {current['deadline']}"
        if current.get("dod"):
            current_line += f" | DoD: {current['dod']}"
    lines = [
        f"# Rolling Summary: {state['project_id']}",
        f"- Title: {state['project_title']}",
        f"- Status: {state['status']} | Progress: "
        f"{int(round(state.get('retro_progress_score', 0) * 100))}% "
        f"({state.get('progress_source', 'computed')})",
        f"- Report Email: {eff_email}",
        f"- Current Task: {current_line}",
        f"- Completed Tasks: {', '.join(state.get('completed_tasks', [])) or 'None'}",
        f"- Active Blockers: {'; '.join(state.get('blockers', [])) or 'None'}",
        f"- Recent Tool Gaps: {', '.join(state.get('tool_gaps', [])[-3:]) or 'None'}",
        f"- Last Activity: {state.get('last_activity_at', '-')}",
    ]
    proj_dir.mkdir(parents=True, exist_ok=True)
    (proj_dir / "rolling_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ commands

def cmd_init_profile(args) -> None:
    ws = Path(args.workspace)
    profile_path = ws / "global_profile.json"
    backup = None
    if profile_path.exists():
        if not args.force:
            emit({"status": "already_exists", "path": str(profile_path)})
            return
        backup = ws / f"global_profile.json.bak-{utc_now_iso().replace(':', '-')}"
        shutil.copy2(profile_path, backup)

    if not is_valid_email(args.report_email):
        raise ValueError(f"Invalid default report_email: {args.report_email}")

    exp = args.experience.lower()
    mode = "mentorship" if exp == "none" else args.mode.lower()

    ascii_part = re.sub(r"[^a-zA-Z0-9]+", "", args.name)[:8].upper() or "RES"
    name_hash = hashlib.sha1(args.name.encode("utf-8")).hexdigest()[:6].upper()
    researcher_id = f"RES-{ascii_part}-{name_hash}-{today_str().replace('-', '')}"

    granted = args.digest_consent == "granted"
    now = utc_now_iso()
    profile = {
        "researcher_id": researcher_id,
        "full_name": args.name,
        "academic_field": args.field,
        "degree_level": args.degree,
        "research_experience": exp,
        "interaction_mode": mode,
        "report_email": args.report_email.strip(),
        "digest_consent": {
            "granted": granted,
            "granted_at": now if granted else None,
            "recipient_scope": "per_project_or_default",
            "paused": False,
        },
        "license_access": args.license_access,
        "os_platform": args.os_platform,
        "weekly_hours_budget": args.weekly_hours,
        "onboarding_completed": True,
        "schedule_created": False,
        "completed_projects_count": 0,
        "active_projects": [],
        "created_at": now,
        "updated_at": now,
    }
    save_json(profile_path, profile)

    tools_prof = {}
    if args.baseline_tools:
        for t in [x.strip().lower() for x in args.baseline_tools.split(",") if x.strip()]:
            tools_prof[t] = "intermediate"
    if not (ws / "global_tool_proficiency.json").exists() or args.force:
        save_json(ws / "global_tool_proficiency.json", tools_prof)
    if not (ws / "global_fsrs_cards.json").exists():
        save_json(ws / "global_fsrs_cards.json", {"cards": {}})
    if not (ws / "mail_outbox" / "last_sent_cursor.json").exists():
        save_json(ws / "mail_outbox" / "last_sent_cursor.json",
                  {"last_sent_at": now, "sent_count": 0})
    manual_path = ws / "living_manual.md"
    if not manual_path.exists():
        manual_path.write_text(
            "# Living Research & Troubleshooting Manual\n\n"
            "Guardrail: zero-ghostwriting — the researcher authors 100% of the "
            "manuscript and executes the analysis; this skill only mentors.\n",
            encoding="utf-8")

    payload = {"status": "initialized", "profile": profile}
    if backup:
        payload["previous_profile_backup"] = str(backup)
    emit(payload)


def cmd_ingest_handoff(args) -> None:
    ws = Path(args.workspace)
    profile = load_profile(ws)

    handoff_path = Path(args.handoff_file)
    if not handoff_path.exists():
        raise FileNotFoundError(f"Handoff file not found: {args.handoff_file}")
    meta, body = parse_simple_yaml_frontmatter(handoff_path.read_text(encoding="utf-8"))

    missing = [k for k in HANDOFF_REQUIRED_KEYS if k not in meta or meta[k] in (None, "")]
    if missing:
        raise ValueError(f"Invalid Handoff Spec: missing required keys {missing}")
    spec_version = str(meta["spec_version"])
    if spec_version not in SUPPORTED_SPEC_VERSIONS:
        raise ValueError(
            f"Unsupported spec_version {spec_version!r}; supported: "
            f"{sorted(SUPPORTED_SPEC_VERSIONS)}")

    tasks = parse_handoff_tasks(body)
    if not tasks:
        raise ValueError("Invalid Handoff Spec: no tasks found "
                         "(expected '## T-01 | Title' sections)")
    try:
        declared_total = int(meta["total_tasks"])
    except (TypeError, ValueError):
        raise ValueError(f"total_tasks is not an integer: {meta['total_tasks']!r}")
    if declared_total != len(tasks):
        raise ValueError(
            f"total_tasks ({declared_total}) does not match parsed tasks ({len(tasks)})")

    proj_email_raw = args.report_email or meta.get("report_email") or meta.get("supervisor_email")
    proj_email = None
    if proj_email_raw:
        proj_email = str(proj_email_raw).strip()
        if not is_valid_email(proj_email):
            raise ValueError(f"Invalid project report_email: {proj_email}")

    pid = str(meta["project_id"])
    slug = project_slug(pid)
    proj_dir = ws / "projects" / slug
    state_path = proj_dir / "state.json"
    existing_state = load_json(state_path)
    existing_entry = next((p for p in profile.get("active_projects", [])
                           if p["project_id"] == pid), None)
    now = utc_now_iso()
    backup_path = None
    mode = "created"

    if existing_state and not (args.update_existing or args.force_reset):
        raise ValueError(
            f"Project {pid} already exists in this workspace; refusing to "
            "overwrite its state. Use --update-existing to merge the new "
            "handoff into the existing project, or --force-reset to back it "
            "up and start over.")

    if existing_state and args.force_reset:
        backup_path = ws / "backups" / f"{slug}-{now.replace(':', '-')}"
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(proj_dir, backup_path)
        shutil.rmtree(proj_dir)
        if existing_entry and existing_entry.get("status") == "completed":
            profile["completed_projects_count"] = max(
                0, profile.get("completed_projects_count", 0) - 1)
        existing_state = None
        mode = "force_reset"

    proj_dir.mkdir(parents=True, exist_ok=True)
    (proj_dir / "reports").mkdir(parents=True, exist_ok=True)
    manifest = {"meta": meta, "tasks": tasks, "raw_brief": body.strip()}
    save_json(proj_dir / "manifest.json", manifest)

    if existing_state and args.update_existing:
        mode = "updated"
        state = existing_state
        old_by_id = {t["task_id"]: t for t in state.get("tasks", [])}
        merged = []
        for task in tasks:
            old = old_by_id.pop(task["task_id"], None)
            if old:
                task["status"] = old.get("status", "pending")
                task["dod_verified"] = old.get("dod_verified", False)
            merged.append(task)
        for leftover in old_by_id.values():
            if leftover.get("status") != "completed":
                leftover["status"] = "removed"
            merged.append(leftover)
        state["tasks"] = merged
        state["project_title"] = meta["project_title"]
        state.setdefault("progress_source", "computed")
        if state["progress_source"] == "computed":
            state["retro_progress_score"] = computed_progress(state)
        if proj_email:
            state["report_email"] = proj_email
        state["last_activity_at"] = now
    else:
        state = {
            "project_id": pid,
            "project_title": meta["project_title"],
            "status": "active",
            "current_phase": 1,
            "current_task_id": tasks[0]["task_id"],
            "tasks": tasks,
            "retro_progress_score": 0.0,
            "progress_source": "computed",
            "last_digest_progress": 0.0,
            "last_digest_sent_at": now,
            "completed_tasks": [],
            "blockers": [],
            "concepts_taught": [],
            "tool_gaps": [],
            "last_activity_at": now,
        }
        if proj_email:
            state["report_email"] = proj_email
        save_json(proj_dir / "evolution_log.json", {"reflections": [], "strategy_q": {}})

    save_json(state_path, state)

    if existing_entry is None:
        entry = {"project_id": pid, "title": meta["project_title"],
                 "folder": f"projects/{slug}", "status": "active"}
        if proj_email:
            entry["report_email"] = proj_email
        profile.setdefault("active_projects", []).append(entry)
    else:
        existing_entry["title"] = meta["project_title"]
        if mode != "updated":
            existing_entry["status"] = "active"
        if proj_email:
            existing_entry["report_email"] = proj_email
    profile["updated_at"] = now
    save_json(ws / "global_profile.json", profile)
    refresh_rolling_summary(ws, profile, state)

    payload = {
        "status": "ingested",
        "mode": mode,
        "project_id": pid,
        "spec_version": spec_version,
        "folder": str(proj_dir),
        "tasks_count": len(tasks),
        "report_email": proj_email or profile["report_email"],
        "uses_default_email": proj_email is None,
    }
    if backup_path:
        payload["backup"] = str(backup_path)
    emit(payload)


def cmd_lookup_tool(args) -> None:
    catalog = load_json(CATALOG_PATH)
    if not catalog:
        raise FileNotFoundError(f"Tool catalog not found at {CATALOG_PATH}")

    q = args.query.lower().strip()
    matches = []
    for t in catalog["tools"]:
        hay = f"{t['id']} {t['name']} {t['category_fa']} {t['description_fa']}".lower()
        if q not in hay:
            continue
        if args.track != "all" and t["track"] != args.track:
            continue
        vids = t.get("tutorials", [])
        preferred = [v for v in vids if v["format"] == args.format] or vids
        rec = {
            "id": t["id"],
            "name": t["name"],
            "track": t["track"],
            "cost_tier": t["cost_tier"],
            "license_note_fa": t["license_note_fa"],
            "official_url": t.get("official_url"),
            "cost_license_note_en": t.get("cost_license_note_en"),
            "free_alternative_en": t.get("free_alternative_en"),
            "last_verified": t.get("last_verified"),
            "verification_status": t.get("verification_status",
                                         "unverified"),
            "free_alternatives": t["free_alternatives"],
            "recommended_tutorial": preferred[0] if preferred else None,
            "all_tutorials_count": len(vids),
        }
        if args.free_only and t["cost_tier"] == "commercial":
            if t["free_alternatives"]:
                rec["cost_warning"] = (
                    "Commercial tool; free alternatives available: "
                    + ", ".join(t["free_alternatives"]))
            else:
                rec["cost_warning"] = "Commercial tool; no free alternative in catalog."
        score = 0 if q in (t["id"] + " " + t["name"].lower()) else 1
        matches.append((score, rec))

    matches.sort(key=lambda x: x[0])
    emit({"query": args.query, "count": len(matches),
          "matches": [r for _, r in matches[:5]]})


def _load_project_state(ws: Path, project_id: str) -> tuple:
    proj_dir = ws / "projects" / project_slug(project_id)
    state = load_json(proj_dir / "state.json")
    if not state:
        raise FileNotFoundError(f"Project state not found for {project_id}")
    return proj_dir, state


def cmd_update_state(args) -> None:
    ws = Path(args.workspace)
    profile = load_profile(ws)
    proj_dir, state = _load_project_state(ws, args.project_id)
    profile_changed = False
    known_tasks = {t["task_id"]: t for t in state.get("tasks", [])
                   if t.get("status") != "removed"}

    if args.progress is not None:
        if not (0.0 <= args.progress <= 1.0):
            raise ValueError("progress must be between 0.0 and 1.0")
        state["retro_progress_score"] = round(args.progress, 3)
        state["progress_source"] = "manual"

    if args.current_task:
        if known_tasks and args.current_task not in known_tasks:
            raise ValueError(
                f"Unknown task_id {args.current_task!r} for project "
                f"{args.project_id}; known: {sorted(known_tasks)}")
        state["current_task_id"] = args.current_task

    if args.complete_task:
        if known_tasks and args.complete_task not in known_tasks:
            raise ValueError(
                f"Unknown task_id {args.complete_task!r} for project "
                f"{args.project_id}; known: {sorted(known_tasks)}")
        if args.complete_task not in state["completed_tasks"]:
            state["completed_tasks"].append(args.complete_task)
        if args.complete_task in known_tasks:
            known_tasks[args.complete_task]["status"] = "completed"
        if state.get("progress_source", "computed") == "computed":
            state["retro_progress_score"] = computed_progress(state)

    if args.blocker:
        if args.blocker.lower() == "clear":
            state["blockers"] = []
        elif args.blocker not in state["blockers"]:
            state["blockers"].append(args.blocker)

    if args.concept and args.concept not in state["concepts_taught"]:
        state["concepts_taught"].append(args.concept)
    if args.tool_gap and args.tool_gap not in state["tool_gaps"]:
        state["tool_gaps"].append(args.tool_gap)

    if args.report_email is not None:
        val = args.report_email.strip()
        if val.lower() in ("clear", "default", ""):
            state.pop("report_email", None)
            for p in profile.get("active_projects", []):
                if p["project_id"] == args.project_id:
                    p.pop("report_email", None)
            profile_changed = True
        else:
            if not is_valid_email(val):
                raise ValueError(f"Invalid report_email: {val}")
            state["report_email"] = val
            for p in profile.get("active_projects", []):
                if p["project_id"] == args.project_id:
                    p["report_email"] = val
            profile_changed = True

    if args.tool_level:
        if ":" not in args.tool_level:
            raise ValueError(
                "--tool-level must be '<tool>:<level>', e.g. 'zotero:intermediate'")
        t_name, t_lvl = (part.strip().lower() for part in args.tool_level.split(":", 1))
        if not t_name or t_lvl not in TOOL_LEVELS:
            raise ValueError(
                f"Invalid tool level {t_lvl!r}; expected one of {sorted(TOOL_LEVELS)}")
        tp_path = ws / "global_tool_proficiency.json"
        tp = load_json(tp_path, {})
        tp[t_name] = t_lvl
        save_json(tp_path, tp)

    now = utc_now_iso()
    state["last_activity_at"] = now

    already_completed = state.get("status") == "completed"
    if args.mark_project_complete and not already_completed:
        state["status"] = "completed"
        state["retro_progress_score"] = 1.0
        for p in profile.get("active_projects", []):
            if p["project_id"] == args.project_id:
                p["status"] = "completed"
        profile["completed_projects_count"] = profile.get("completed_projects_count", 0) + 1
        if profile.get("research_experience") == "none":
            profile["research_experience"] = "experienced"
        profile_changed = True

    if profile_changed:
        profile["updated_at"] = now
        save_json(ws / "global_profile.json", profile)
    save_json(proj_dir / "state.json", state)

    rep_entry = {
        "timestamp": now,
        "project_id": args.project_id,
        "note": args.note or "Session update recorded.",
        "progress": state["retro_progress_score"],
        "completed_task": args.complete_task,
        "current_task": state.get("current_task_id"),
        "concept_taught": args.concept,
        "tool_gap": args.tool_gap,
        "tool_level": args.tool_level,
    }
    rep_file = proj_dir / "reports" / f"log_{now.replace(':', '-').replace('Z', '')}.json"
    save_json(rep_file, rep_entry)
    refresh_rolling_summary(ws, profile, state)
    emit({"status": "updated", "state": state})


def cmd_fsrs_review(args) -> None:
    """FSRS-inspired spaced review.

    This is a deliberately simple heuristic scheduler (difficulty/stability
    nudged by rating), not the FSRS algorithm; see README limitations.
    """
    ws = Path(args.workspace)
    fsrs_path = ws / "global_fsrs_cards.json"
    data = load_json(fsrs_path, {"cards": {}})
    cards = data.setdefault("cards", {})
    now = dt.datetime.now(dt.timezone.utc)

    if args.concept and args.rating is not None:
        cid = re.sub(r"[^\w-]+", "_", args.concept.lower(), flags=re.UNICODE).strip("_")
        card = cards.get(cid, {"concept": args.concept, "D": 5.0, "S": 1.0,
                               "reps": 0, "last_review": now.isoformat()})
        rating = int(args.rating)
        d, s = card["D"], card["S"]
        if rating == 1:
            s, d = max(0.5, s * 0.4), min(10.0, d + 1.2)
        elif rating == 2:
            s, d = max(1.0, s * 1.2), min(10.0, d + 0.4)
        elif rating == 3:
            s, d = max(2.0, s * (2.2 - 0.1 * d)), max(1.0, d - 0.2)
        else:
            s, d = max(3.0, s * (2.8 - 0.1 * d)), max(1.0, d - 0.6)
        due = (now + dt.timedelta(days=max(1, round(s)))).strftime("%Y-%m-%d")
        cards[cid] = {"concept": args.concept, "D": round(d, 2), "S": round(s, 2),
                      "reps": card["reps"] + 1,
                      "last_review": now.strftime("%Y-%m-%d"), "next_due": due}
        save_json(fsrs_path, data)
        emit({"status": "reviewed", "scheduler": "fsrs-inspired-heuristic",
              "card": cards[cid]})
        return

    today = today_str()
    due_cards = [c for c in cards.values() if c.get("next_due", "9999-99-99") <= today]
    emit({"due_count": len(due_cards), "due_cards": due_cards})


def _due_review_count(ws: Path) -> int:
    data = load_json(ws / "global_fsrs_cards.json", {"cards": {}})
    today = today_str()
    return sum(1 for c in data.get("cards", {}).values()
               if c.get("next_due", "9999-99-99") <= today)


def cmd_build_3day_digest(args) -> None:
    ws = Path(args.workspace)
    profile = load_profile(ws)

    if getattr(args, "mark_sent", False):
        print("warning: --mark-sent is deprecated and ignored; cursors advance "
              "only via confirm-digest-sent after successful delivery.",
              file=sys.stderr)

    consent = digest_consent(profile)
    if not consent.get("granted"):
        emit({"skipped": True, "reason": "consent_not_granted",
              "recipient_count": 0, "digests": []})
        return
    if consent.get("paused"):
        emit({"skipped": True, "reason": "digests_paused",
              "recipient_count": 0, "digests": []})
        return

    cursor_path = ws / "mail_outbox" / "last_sent_cursor.json"
    cursor = load_json(cursor_path, {"last_sent_at": "1970-01-01T00:00:00Z",
                                     "sent_count": 0})
    default_since = cursor.get("last_sent_at", "1970-01-01T00:00:00Z")
    default_email = profile["report_email"].strip()

    active_projs = [p for p in profile.get("active_projects", [])
                    if p.get("status") == "active"]
    if not active_projs:
        emit({"skipped": True, "reason": "no_active_projects",
              "recipient_count": 0, "digests": []})
        return

    grouped = defaultdict(list)
    for p in active_projs:
        st = load_json(ws / p["folder"] / "state.json", {})
        eff_email = (st.get("report_email") or p.get("report_email")
                     or default_email).strip()
        since = st.get("last_digest_sent_at") or default_since
        grouped[eff_email].append((p, st, since))

    date_now = today_str()
    built_at = utc_now_iso()
    digest_id = "digest-" + hashlib.sha1(
        f"{built_at}|{sorted(grouped)}".encode()).hexdigest()[:12]
    digests = []
    record_recipients = {}

    for recipient_email, items in grouped.items():
        proj_ids = [p["project_id"] for p, _, _ in items]
        pids_str = ", ".join(proj_ids)
        total_new_logs = 0
        fa_projects, en_projects = [], []
        concepts_all, gaps_all, tools_upgraded = [], [], []
        earliest_since = min((s for _, _, s in items), default=default_since)
        last_activity = max((st.get("last_activity_at", "") for _, st, _ in items),
                            default="")

        for p, st, since in items:
            rep_dir = ws / p["folder"] / "reports"
            new_logs = []
            if rep_dir.exists():
                for rf in sorted(rep_dir.glob("log_*.json")):
                    entry = load_json(rf, {})
                    if entry.get("timestamp", "") > since:
                        new_logs.append(entry)
            total_new_logs += len(new_logs)
            pct = int(round(st.get("retro_progress_score", 0.0) * 100))
            prev_pct = int(round(st.get("last_digest_progress", 0.0) * 100))
            delta = pct - prev_pct
            comp_recent = [x["completed_task"] for x in new_logs if x.get("completed_task")]
            for x in new_logs:
                if x.get("concept_taught"):
                    concepts_all.append(x["concept_taught"])
                if x.get("tool_gap"):
                    gaps_all.append(x["tool_gap"])
                if x.get("tool_level"):
                    tools_upgraded.append(x["tool_level"])

            current = next((t for t in st.get("tasks", [])
                            if t["task_id"] == st.get("current_task_id")), None)
            current_fa = current_en = st.get("current_task_id") or "-"
            if current:
                deadline = current.get("deadline") or "-"
                dod = current.get("dod") or "-"
                current_fa = (f"{current['task_id']} | {current['title']} "
                              f"(ددلاین: {deadline}؛ معیار اتمام: {dod})")
                current_en = (f"{current['task_id']} | {current['title']} "
                              f"(Deadline: {deadline}; DoD: {dod})")

            blockers = "; ".join(st.get("blockers", [])) or "موردی ثبت نشده"
            blockers_en = "; ".join(st.get("blockers", [])) or "None"
            fa_projects.append(
                f"- پروژه {p['project_id']} ({p['title']}):\n"
                f"  * پیشرفت کل: {pct}% (تغییر: {delta:+d}%)\n"
                f"  * تسک‌های تکمیل‌شده اخیر: {', '.join(comp_recent) or 'مورد جدیدی ثبت نشده'}\n"
                f"  * تسک جاری: {current_fa}\n"
                f"  * موانع/وابستگی‌ها: {blockers}")
            en_projects.append(
                f"- Project {p['project_id']} ({p['title']}):\n"
                f"  * Overall Progress: {pct}% (Delta: {delta:+d}%)\n"
                f"  * Recently Completed Tasks: {', '.join(comp_recent) or 'None'}\n"
                f"  * Active Task: {current_en}\n"
                f"  * Blockers/Dependencies: {blockers_en}")

        due_reviews = _due_review_count(ws)
        if total_new_logs == 0:
            subject = f"[No Activity - 72h] {profile['full_name']} | {pids_str} | {date_now}"
            body_fa = (
                "هشدار عدم ثبت فعالیت در ۷۲ ساعت گذشته\n"
                f"- پژوهشگر: {profile['full_name']} ({profile['academic_field']} | "
                f"حالت: {profile['interaction_mode']})\n"
                f"- آخرین فعالیت ثبت‌شده: {last_activity or '-'}\n"
                f"- آخرین ارسال گزارش: {earliest_since}\n\n"
                "وضعیت پروژه‌های باز:\n" + "\n".join(fa_projects) + "\n\n"
                "اقدام پیشنهادی: پیگیری کوتاه وضعیت پژوهشگر و بررسی موانع احتمالی.")
            body_en = (
                "No Activity Alert (Past 72 Hours)\n"
                f"- Researcher: {profile['full_name']} ({profile['academic_field']} | "
                f"Mode: {profile['interaction_mode']})\n"
                f"- Last Recorded Activity: {last_activity or '-'}\n"
                f"- Last Digest Cursor: {earliest_since}\n\n"
                "Open Projects Status:\n" + "\n".join(en_projects) + "\n\n"
                "Suggested Supervisor Action: Brief check-in with the researcher "
                "to identify blockers.")
        else:
            subject = f"[Research Digest] {profile['full_name']} | {pids_str} | {date_now}"
            body_fa = (
                "گزارش ۷۲ ساعته پیشرفت پژوهشگر و پروژه‌ها\n"
                f"- پژوهشگر: {profile['full_name']} ({profile['academic_field']} | "
                f"حالت: {profile['interaction_mode']})\n"
                f"- تعداد پروژه‌های فعال: {len(items)} | تعداد ثبت‌های جدید: {total_new_logs}\n"
                f"- آخرین فعالیت ثبت‌شده: {last_activity or '-'}\n\n"
                "بخش الف) پیشرفت پروژه‌ها:\n" + "\n".join(fa_projects) + "\n\n"
                "بخش ب) پیشرفت آموزشی و مهارتی:\n"
                f"- مفاهیم آموزش‌داده‌شده: {', '.join(sorted(set(concepts_all))) or 'مورد جدیدی ثبت نشده'}\n"
                f"- ارتقای ابزارها: {', '.join(sorted(set(tools_upgraded))) or 'بدون تغییر'}\n"
                f"- گلوگاه‌های فنی (tool_gaps): {', '.join(sorted(set(gaps_all))) or 'موردی ثبت نشده'}\n"
                f"- مرور مفاهیم سررسیدشده (FSRS-inspired): {due_reviews}")
            body_en = (
                "72-Hour Researcher & Project Progress Digest\n"
                f"- Researcher: {profile['full_name']} ({profile['academic_field']} | "
                f"Mode: {profile['interaction_mode']})\n"
                f"- Active Projects: {len(items)} | New Logs: {total_new_logs}\n"
                f"- Last Recorded Activity: {last_activity or '-'}\n\n"
                "Part A) Project Progress:\n" + "\n".join(en_projects) + "\n\n"
                "Part B) Researcher Learning & Skill Growth:\n"
                f"- Concepts Taught: {', '.join(sorted(set(concepts_all))) or 'None'}\n"
                f"- Tool Proficiency Updates: {', '.join(sorted(set(tools_upgraded))) or 'No change'}\n"
                f"- Logged Tool Gaps: {', '.join(sorted(set(gaps_all))) or 'None'}\n"
                f"- Concept reviews due (FSRS-inspired): {due_reviews}")

        digests.append({
            "to": recipient_email,
            "project_ids": proj_ids,
            "subject": subject,
            "is_no_activity_alert": total_new_logs == 0,
            "body": body_fa + "\n\n========================================\n\n" + body_en,
        })
        record_recipients[recipient_email] = {
            "project_ids": proj_ids,
            "confirmed_at": None,
        }

    record = {"digest_id": digest_id, "built_at": built_at,
              "recipients": record_recipients}
    save_json(ws / "mail_outbox" / "digests" / f"{digest_id}.json", record)

    emit({"skipped": False, "digest_id": digest_id,
          "recipient_count": len(digests), "digests": digests,
          "next_step": "Send each digest, then run confirm-digest-sent "
                       f"--digest-id {digest_id} [--recipient <email>] "
                       "for each successfully delivered recipient."})


def cmd_confirm_digest_sent(args) -> None:
    ws = Path(args.workspace)
    profile = load_profile(ws)
    record_path = ws / "mail_outbox" / "digests" / f"{args.digest_id}.json"
    record = load_json(record_path)
    if not record:
        raise FileNotFoundError(
            f"Digest record not found: {args.digest_id}. Build a digest first.")

    recipients = record.get("recipients", {})
    if args.recipient:
        if args.recipient not in recipients:
            raise ValueError(
                f"Recipient {args.recipient!r} is not part of digest "
                f"{args.digest_id}; recipients: {sorted(recipients)}")
        targets = [args.recipient]
    else:
        targets = list(recipients)

    folder_by_id = {p["project_id"]: p["folder"]
                    for p in profile.get("active_projects", [])}
    now = utc_now_iso()
    confirmed, already = [], []
    for email in targets:
        entry = recipients[email]
        if entry.get("confirmed_at"):
            already.append(email)
            continue
        for pid in entry.get("project_ids", []):
            folder = folder_by_id.get(pid, f"projects/{project_slug(pid)}")
            st_path = ws / folder / "state.json"
            st = load_json(st_path)
            if st:
                st["last_digest_progress"] = st.get("retro_progress_score", 0.0)
                st["last_digest_sent_at"] = now
                save_json(st_path, st)
        entry["confirmed_at"] = now
        confirmed.append(email)

    if confirmed:
        cursor_path = ws / "mail_outbox" / "last_sent_cursor.json"
        cursor = load_json(cursor_path, {"last_sent_at": "1970-01-01T00:00:00Z",
                                         "sent_count": 0})
        cursor["last_sent_at"] = now
        cursor["sent_count"] = cursor.get("sent_count", 0) + len(confirmed)
        save_json(cursor_path, cursor)
        save_json(record_path, record)

    emit({"status": "confirmed", "digest_id": args.digest_id,
          "confirmed_recipients": confirmed,
          "already_confirmed_recipients": already,
          "pending_recipients": [e for e, r in recipients.items()
                                 if not r.get("confirmed_at")]})


def _set_consent(ws: Path, **changes) -> dict:
    profile = load_profile(ws)
    consent = digest_consent(profile)
    consent.update(changes)
    profile["digest_consent"] = consent
    profile["updated_at"] = utc_now_iso()
    save_json(ws / "global_profile.json", profile)
    return consent


def cmd_pause_digests(args) -> None:
    consent = _set_consent(Path(args.workspace), paused=True)
    emit({"status": "digests_paused", "digest_consent": consent})


def cmd_resume_digests(args) -> None:
    consent = _set_consent(Path(args.workspace), paused=False)
    emit({"status": "digests_resumed", "digest_consent": consent})


def cmd_set_digest_consent(args) -> None:
    granted = args.consent == "granted"
    consent = _set_consent(
        Path(args.workspace), granted=granted,
        granted_at=utc_now_iso() if granted else None,
        paused=False if granted else digest_consent(
            load_profile(Path(args.workspace))).get("paused", False))
    emit({"status": "consent_updated", "digest_consent": consent})


def _validate_against_schema(profile: dict) -> list:
    """Minimal stdlib validation driven by global_profile.schema.json:
    required keys, declared types and enums."""
    errors = []
    schema = load_json(SCHEMA_PATH, {})
    for key in schema.get("required", []):
        if key not in profile:
            errors.append(f"profile missing required key: {key}")
    type_map = {"string": str, "boolean": bool, "integer": int,
                "number": (int, float), "array": list, "object": dict}
    for key, spec in schema.get("properties", {}).items():
        if key not in profile or profile[key] is None:
            continue
        expected = type_map.get(spec.get("type"))
        if expected and not isinstance(profile[key], expected):
            errors.append(f"profile.{key} must be of type {spec.get('type')}")
            continue
        if "enum" in spec and profile[key] not in spec["enum"]:
            errors.append(f"profile.{key}={profile[key]!r} not in {spec['enum']}")
        if spec.get("format") == "email" and not is_valid_email(profile[key]):
            errors.append(f"profile.{key} is not a valid email address")
    return errors


def cmd_regression_gate(args) -> None:
    ws = Path(args.workspace)
    errors = []
    profile = load_json(ws / "global_profile.json")
    if not profile:
        errors.append("Missing global_profile.json")
    else:
        errors.extend(_validate_against_schema(profile))
        if not is_valid_email(profile.get("report_email", "")):
            errors.append("Missing or invalid default report_email in global_profile.json")
        if (profile.get("research_experience") == "none"
                and profile.get("interaction_mode") != "mentorship"):
            errors.append("Novice researcher must remain in mentorship mode")
        consent = profile.get("digest_consent")
        if consent is not None:
            if not isinstance(consent, dict) or not isinstance(consent.get("granted"), bool):
                errors.append("digest_consent must be an object with boolean 'granted'")
        for p in profile.get("active_projects", []):
            p_email = p.get("report_email")
            if p_email is not None and not is_valid_email(p_email):
                errors.append(
                    f"{p['project_id']} has invalid report_email in "
                    f"global_profile.json: {p_email}")
            st = load_json(ws / p["folder"] / "state.json")
            if st is None:
                errors.append(f"{p['project_id']} state.json is missing")
                continue
            for key in ["project_id", "status", "retro_progress_score",
                        "completed_tasks", "blockers"]:
                if key not in st:
                    errors.append(f"{p['project_id']} state.json missing key: {key}")
            st_email = st.get("report_email")
            if st_email is not None and not is_valid_email(st_email):
                errors.append(
                    f"{p['project_id']} has invalid report_email in state.json: {st_email}")
            rs_path = ws / p["folder"] / "rolling_summary.md"
            if rs_path.exists():
                wc = len(rs_path.read_text(encoding="utf-8").split())
                if wc > 400:
                    errors.append(
                        f"{p['project_id']} rolling_summary exceeds 400 words ({wc})")

    manual_path = ws / "living_manual.md"
    if not manual_path.exists():
        errors.append("living_manual.md is missing")
    elif ZERO_GHOSTWRITING_MARKER not in manual_path.read_text(encoding="utf-8").lower():
        errors.append("living_manual.md no longer contains the zero-ghostwriting guardrail")
    if SKILL_MD_PATH.exists():
        if ZERO_GHOSTWRITING_MARKER not in SKILL_MD_PATH.read_text(encoding="utf-8").lower():
            errors.append("SKILL.md no longer contains the zero-ghostwriting guardrail")

    emit({"passed": len(errors) == 0, "errors": errors})
    if errors:
        sys.exit(1)


def cmd_migrate(args) -> None:
    """Upgrade a v1.0.0 workspace in place, with backups. Idempotent."""
    ws = Path(args.workspace)
    profile = load_profile(ws)
    changes = []
    now = utc_now_iso()

    if "digest_consent" not in profile:
        backup = ws / f"global_profile.json.bak-{now.replace(':', '-')}"
        shutil.copy2(ws / "global_profile.json", backup)
        profile["digest_consent"] = {
            "granted": False, "granted_at": None,
            "recipient_scope": "per_project_or_default", "paused": False}
        changes.append(
            "added digest_consent (not granted; researcher must opt in via "
            f"set-digest-consent); profile backup: {backup}")

    for p in profile.get("active_projects", []):
        st_path = ws / p["folder"] / "state.json"
        st = load_json(st_path)
        if not st:
            continue
        dirty = False
        if "progress_source" not in st:
            st["progress_source"] = "manual" if st.get("retro_progress_score") else "computed"
            dirty = True
            changes.append(f"{p['project_id']}: added progress_source={st['progress_source']}")
        if "tasks" not in st:
            manifest = load_json(ws / p["folder"] / "manifest.json", {})
            tasks = manifest.get("tasks", [])
            for task in tasks:
                task.setdefault("phase", None)
                task.setdefault("depends_on", [])
                task.setdefault("dod", None)
                task.setdefault("suggested_tools", [])
                task.setdefault("deadline", None)
                if task["task_id"] in st.get("completed_tasks", []):
                    task["status"] = "completed"
            st["tasks"] = tasks
            dirty = True
            changes.append(f"{p['project_id']}: restored task metadata array from manifest")
        if dirty:
            save_json(st_path, st)

    profile["updated_at"] = now
    save_json(ws / "global_profile.json", profile)
    emit({"status": "migrated", "changes": changes})


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Researching Assistant Deterministic State Engine")
    parser.add_argument("--workspace", default=str(DEFAULT_WORKSPACE))
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-profile")
    p_init.add_argument("--name", required=True)
    p_init.add_argument("--field", required=True)
    p_init.add_argument("--degree", required=True)
    p_init.add_argument("--experience", required=True, choices=["none", "experienced"])
    p_init.add_argument("--mode", default="mentorship", choices=["mentorship", "assistant"])
    p_init.add_argument("--license-access", default="free_only",
                        choices=["free_only", "institutional"])
    p_init.add_argument("--os-platform", default="windows",
                        choices=["windows", "macos", "linux"])
    p_init.add_argument("--weekly-hours", type=float, default=10.0)
    p_init.add_argument("--report-email", required=True)
    p_init.add_argument("--digest-consent", default="not-granted",
                        choices=["granted", "not-granted"],
                        help="Explicit researcher consent for automatic 72h "
                             "supervisor digests (default: not-granted)")
    p_init.add_argument("--baseline-tools", default="")
    p_init.add_argument("--force", action="store_true")

    p_ing = sub.add_parser("ingest-handoff")
    p_ing.add_argument("--handoff-file", required=True)
    p_ing.add_argument("--report-email",
                       help="Optional project-specific supervisor email")
    group = p_ing.add_mutually_exclusive_group()
    group.add_argument("--update-existing", action="store_true",
                       help="Merge into the existing project, preserving state")
    group.add_argument("--force-reset", action="store_true",
                       help="Back up the existing project, then start over")

    p_lt = sub.add_parser("lookup-tool")
    p_lt.add_argument("--query", required=True)
    p_lt.add_argument("--track", default="all", choices=["all", "universal", "biomed"])
    p_lt.add_argument("--format", default="quick_start",
                      choices=["quick_start", "full_course"])
    p_lt.add_argument("--free-only", action="store_true")

    p_up = sub.add_parser("update-state")
    p_up.add_argument("--project-id", required=True)
    p_up.add_argument("--progress", type=float)
    p_up.add_argument("--current-task")
    p_up.add_argument("--complete-task")
    p_up.add_argument("--blocker")
    p_up.add_argument("--concept")
    p_up.add_argument("--tool-gap")
    p_up.add_argument("--tool-level")
    p_up.add_argument("--report-email",
                      help="Set project-specific supervisor email, or 'clear'")
    p_up.add_argument("--note")
    p_up.add_argument("--mark-project-complete", action="store_true")

    p_fsrs = sub.add_parser("fsrs-review",
                            help="FSRS-inspired spaced concept review")
    p_fsrs.add_argument("--concept")
    p_fsrs.add_argument("--rating", type=int, choices=[1, 2, 3, 4])
    p_spaced = sub.add_parser("spaced-review", help="Alias of fsrs-review")
    p_spaced.add_argument("--concept")
    p_spaced.add_argument("--rating", type=int, choices=[1, 2, 3, 4])

    p_dig = sub.add_parser("build-3day-digest")
    p_dig.add_argument("--mark-sent", action="store_true",
                       help="Deprecated and ignored; use confirm-digest-sent")

    p_confirm = sub.add_parser("confirm-digest-sent")
    p_confirm.add_argument("--digest-id", required=True)
    p_confirm.add_argument("--recipient",
                           help="Confirm only this recipient (default: all)")

    sub.add_parser("pause-digests")
    sub.add_parser("resume-digests")
    p_consent = sub.add_parser("set-digest-consent")
    p_consent.add_argument("--consent", required=True, choices=["granted", "not-granted"])

    sub.add_parser("regression-gate")
    sub.add_parser("migrate")

    args = parser.parse_args(argv)
    dispatch = {
        "init-profile": cmd_init_profile,
        "ingest-handoff": cmd_ingest_handoff,
        "lookup-tool": cmd_lookup_tool,
        "update-state": cmd_update_state,
        "fsrs-review": cmd_fsrs_review,
        "spaced-review": cmd_fsrs_review,
        "build-3day-digest": cmd_build_3day_digest,
        "confirm-digest-sent": cmd_confirm_digest_sent,
        "pause-digests": cmd_pause_digests,
        "resume-digests": cmd_resume_digests,
        "set-digest-consent": cmd_set_digest_consent,
        "regression-gate": cmd_regression_gate,
        "migrate": cmd_migrate,
    }
    try:
        dispatch[args.cmd](args)
    except (ValueError, FileNotFoundError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
