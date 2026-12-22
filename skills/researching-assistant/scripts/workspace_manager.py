#!/usr/bin/env python3
"""Deterministic single-writer state, tool-lookup, FSRS, and bilingual 72h digest engine for researching-assistant."""

import argparse
import datetime as dt
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

DEFAULT_WORKSPACE = Path("researcher_workspace")
CATALOG_PATH = Path(__file__).resolve().parent.parent / "references" / "tools" / "tools_catalog.json"


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def today_str() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def is_valid_email(value: str) -> bool:
    return bool(value and re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value.strip()))


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def parse_simple_yaml_frontmatter(md_text: str) -> tuple[dict, str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", md_text, re.DOTALL)
    if not m:
        raise ValueError("Missing YAML frontmatter delimited by ---")
    raw_yaml, body = m.group(1), m.group(2)
    meta = {}
    for line in raw_yaml.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        if v.startswith("[") and v.endswith("]"):
            inner = v[1:-1].strip()
            meta[k] = [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()] if inner else []
        elif v.isdigit():
            meta[k] = int(v)
        else:
            meta[k] = v.strip('"').strip("'")
    return meta, body


def cmd_init_profile(args) -> None:
    ws = Path(args.workspace)
    profile_path = ws / "global_profile.json"
    if profile_path.exists() and not args.force:
        print(json.dumps({"status": "already_exists", "path": str(profile_path)}, ensure_ascii=False))
        return

    if not is_valid_email(args.report_email):
        raise ValueError(f"Invalid default report_email: {args.report_email}")

    exp = args.experience.lower()
    if exp not in ("none", "experienced"):
        raise ValueError("experience must be 'none' or 'experienced'")
    mode = "mentorship" if exp == "none" else args.mode.lower()
    if mode not in ("mentorship", "assistant"):
        raise ValueError("mode must be 'mentorship' or 'assistant'")

    researcher_id = "RES-" + re.sub(r"[^a-zA-Z0-9]+", "", args.name)[:8].upper() + "-" + today_str().replace("-", "")
    profile = {
        "researcher_id": researcher_id,
        "full_name": args.name,
        "academic_field": args.field,
        "degree_level": args.degree,
        "research_experience": exp,
        "interaction_mode": mode,
        "report_email": args.report_email.strip(),
        "license_access": args.license_access,
        "os_platform": args.os_platform,
        "weekly_hours_budget": args.weekly_hours,
        "onboarding_completed": True,
        "schedule_created": False,
        "completed_projects_count": 0,
        "active_projects": [],
        "created_at": utc_now_iso(),
        "updated_at": utc_now_iso(),
    }
    save_json(profile_path, profile)

    tools_prof = {}
    if args.baseline_tools:
        for t in [x.strip().lower() for x in args.baseline_tools.split(",") if x.strip()]:
            tools_prof[t] = "intermediate"
    save_json(ws / "global_tool_proficiency.json", tools_prof)
    save_json(ws / "global_fsrs_cards.json", {"cards": {}})
    save_json(ws / "mail_outbox" / "last_sent_cursor.json", {"last_sent_at": utc_now_iso(), "sent_count": 0})
    manual_path = ws / "living_manual.md"
    if not manual_path.exists():
        manual_path.write_text("# Living Research & Troubleshooting Manual\n\n", encoding="utf-8")

    print(json.dumps({"status": "initialized", "profile": profile}, ensure_ascii=False, indent=2))


def cmd_ingest_handoff(args) -> None:
    ws = Path(args.workspace)
    profile_path = ws / "global_profile.json"
    profile = load_json(profile_path)
    if not profile:
        raise FileNotFoundError("global_profile.json not found. Run init-profile first.")

    handoff_text = Path(args.handoff_file).read_text(encoding="utf-8")
    meta, body = parse_simple_yaml_frontmatter(handoff_text)

    required = ["spec_version", "project_id", "project_title", "study_type", "primary_guideline"]
    missing = [r for r in required if r not in meta]
    if missing:
        raise ValueError(f"Invalid Handoff Spec v1.0: missing keys {missing}")

    proj_email_raw = args.report_email or meta.get("report_email") or meta.get("supervisor_email")
    proj_email = None
    if proj_email_raw:
        proj_email = str(proj_email_raw).strip()
        if not is_valid_email(proj_email):
            raise ValueError(f"Invalid project report_email: {proj_email}")

    pid = meta["project_id"]
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", pid)
    proj_dir = ws / "projects" / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    (proj_dir / "reports").mkdir(parents=True, exist_ok=True)

    # Parse tasks from markdown sections (## T-01 | Title)
    tasks = []
    for m in re.finditer(r"^##\s+(T-\d+)\s*\|\s*(.+)$", body, re.MULTILINE):
        tid, title = m.group(1).strip(), m.group(2).strip()
        tasks.append({"task_id": tid, "title": title, "status": "pending", "dod_verified": False})

    now = utc_now_iso()
    manifest = {"meta": meta, "tasks": tasks, "raw_brief": body.strip()}
    save_json(proj_dir / "manifest.json", manifest)

    state = {
        "project_id": pid,
        "project_title": meta["project_title"],
        "status": "active",
        "current_phase": 1,
        "current_task_id": tasks[0]["task_id"] if tasks else None,
        "retro_progress_score": 0.0,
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
    save_json(proj_dir / "state.json", state)
    save_json(proj_dir / "evolution_log.json", {"reflections": [], "strategy_q": {}})

    eff_email = proj_email or profile["report_email"]
    summary = (
        f"# Rolling Summary: {pid}\n"
        f"- Title: {meta['project_title']}\n"
        f"- Study Type: {meta['study_type']} ({meta['primary_guideline']})\n"
        f"- Report Email: {eff_email}\n"
        f"- Current Task: {state['current_task_id']} | Progress: 0%\n"
        f"- Active Blockers: None\n"
    )
    (proj_dir / "rolling_summary.md").write_text(summary, encoding="utf-8")

    # Register in global_profile without duplicating
    existing = [p for p in profile["active_projects"] if p["project_id"] == pid]
    if not existing:
        entry = {
            "project_id": pid,
            "title": meta["project_title"],
            "folder": f"projects/{slug}",
            "status": "active",
        }
        if proj_email:
            entry["report_email"] = proj_email
        profile["active_projects"].append(entry)
    elif proj_email:
        existing[0]["report_email"] = proj_email
    profile["updated_at"] = now
    save_json(profile_path, profile)

    print(json.dumps({
        "status": "ingested",
        "project_id": pid,
        "folder": str(proj_dir),
        "tasks_count": len(tasks),
        "report_email": eff_email,
        "uses_default_email": proj_email is None,
    }, ensure_ascii=False, indent=2))


def cmd_lookup_tool(args) -> None:
    catalog = load_json(CATALOG_PATH)
    if not catalog:
        raise FileNotFoundError(f"Tool catalog not found at {CATALOG_PATH}")

    q = args.query.lower().strip()
    matches = []
    for t in catalog["tools"]:
        hay = f"{t['id']} {t['name']} {t['category_fa']} {t['description_fa']}".lower()
        if q in hay:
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
                "free_alternatives": t["free_alternatives"],
                "recommended_tutorial": preferred[0] if preferred else None,
                "all_tutorials_count": len(vids),
            }
            if args.free_only and t["cost_tier"] == "commercial" and t["free_alternatives"]:
                rec["cost_warning"] = f"Commercial tool; free alternatives available: {', '.join(t['free_alternatives'])}"
            score = 0 if q in (t["id"] + " " + t["name"].lower()) else 1
            matches.append((score, rec))

    matches.sort(key=lambda x: x[0])
    ranked = [r for _, r in matches[:5]]
    print(json.dumps({"query": args.query, "count": len(matches), "matches": ranked}, ensure_ascii=False, indent=2))


def cmd_update_state(args) -> None:
    ws = Path(args.workspace)
    profile_path = ws / "global_profile.json"
    profile = load_json(profile_path)
    proj_dir = ws / "projects" / re.sub(r"[^a-zA-Z0-9_-]+", "_", args.project_id)
    state_path = proj_dir / "state.json"
    state = load_json(state_path)
    if not state:
        raise FileNotFoundError(f"Project state not found for {args.project_id}")

    profile_changed = False
    if args.progress is not None:
        if not (0.0 <= args.progress <= 1.0):
            raise ValueError("progress must be between 0.0 and 1.0")
        state["retro_progress_score"] = round(args.progress, 3)

    if args.current_task:
        state["current_task_id"] = args.current_task

    if args.complete_task:
        if args.complete_task not in state["completed_tasks"]:
            state["completed_tasks"].append(args.complete_task)

    if args.blocker:
        if args.blocker.lower() == "clear":
            state["blockers"] = []
        elif args.blocker not in state["blockers"]:
            state["blockers"].append(args.blocker)

    if args.concept:
        if args.concept not in state["concepts_taught"]:
            state["concepts_taught"].append(args.concept)

    if args.tool_gap:
        if args.tool_gap not in state["tool_gaps"]:
            state["tool_gaps"].append(args.tool_gap)

    if args.report_email is not None:
        val = args.report_email.strip()
        if val.lower() in ("clear", "default", ""):
            state.pop("report_email", None)
            for p in profile["active_projects"]:
                if p["project_id"] == args.project_id:
                    p.pop("report_email", None)
            profile_changed = True
        else:
            if not is_valid_email(val):
                raise ValueError(f"Invalid report_email: {val}")
            state["report_email"] = val
            for p in profile["active_projects"]:
                if p["project_id"] == args.project_id:
                    p["report_email"] = val
            profile_changed = True

    if args.tool_level:
        t_name, t_lvl = args.tool_level.split(":", 1)
        tp_path = ws / "global_tool_proficiency.json"
        tp = load_json(tp_path, {})
        tp[t_name.strip().lower()] = t_lvl.strip().lower()
        save_json(tp_path, tp)

    now = utc_now_iso()
    state["last_activity_at"] = now

    # Project completion auto-upgrade rule
    if args.mark_project_complete:
        state["status"] = "completed"
        state["retro_progress_score"] = 1.0
        for p in profile["active_projects"]:
            if p["project_id"] == args.project_id:
                p["status"] = "completed"
        profile["completed_projects_count"] = profile.get("completed_projects_count", 0) + 1
        if profile["research_experience"] == "none":
            profile["research_experience"] = "experienced"
        profile_changed = True

    if profile_changed:
        profile["updated_at"] = now
        save_json(profile_path, profile)

    save_json(state_path, state)

    # Write timestamped report entry
    rep_entry = {
        "timestamp": now,
        "project_id": args.project_id,
        "note": args.note or "Session update recorded.",
        "progress": state["retro_progress_score"],
        "completed_task": args.complete_task,
        "current_task": state["current_task_id"],
        "concept_taught": args.concept,
        "tool_gap": args.tool_gap,
        "tool_level": args.tool_level,
    }
    rep_file = proj_dir / "reports" / f"log_{now.replace(':', '-').replace('Z', '')}.json"
    save_json(rep_file, rep_entry)

    eff_email = state.get("report_email") or profile["report_email"]
    # Refresh rolling_summary.md (strictly under 400 words)
    summary_lines = [
        f"# Rolling Summary: {state['project_id']}",
        f"- Title: {state['project_title']}",
        f"- Status: {state['status']} | Progress: {int(state['retro_progress_score'] * 100)}%",
        f"- Report Email: {eff_email}",
        f"- Current Task: {state['current_task_id']}",
        f"- Completed Tasks: {', '.join(state['completed_tasks']) or 'None'}",
        f"- Active Blockers: {'; '.join(state['blockers']) or 'None'}",
        f"- Recent Tool Gaps: {', '.join(state['tool_gaps'][-3:]) or 'None'}",
        f"- Last Note ({today_str()}): {(args.note or '')[:300]}",
    ]
    (proj_dir / "rolling_summary.md").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

    print(json.dumps({"status": "updated", "state": state}, ensure_ascii=False, indent=2))


def cmd_fsrs_review(args) -> None:
    ws = Path(args.workspace)
    fsrs_path = ws / "global_fsrs_cards.json"
    data = load_json(fsrs_path, {"cards": {}})
    cards = data["cards"]
    now = dt.datetime.now(dt.timezone.utc)

    if args.concept and args.rating is not None:
        cid = re.sub(r"[^a-zA-Z0-9_-]+", "_", args.concept.lower()).strip("_")
        card = cards.get(cid, {"concept": args.concept, "D": 5.0, "S": 1.0, "reps": 0, "last_review": now.isoformat()})
        rating = int(args.rating)  # 1=Again, 2=Hard, 3=Good, 4=Easy
        d = card["D"]
        s = card["S"]
        if rating == 1:
            s = max(0.5, s * 0.4)
            d = min(10.0, d + 1.2)
        elif rating == 2:
            s = max(1.0, s * 1.2)
            d = min(10.0, d + 0.4)
        elif rating == 3:
            s = max(2.0, s * (2.2 - 0.1 * d))
            d = max(1.0, d - 0.2)
        else:
            s = max(3.0, s * (2.8 - 0.1 * d))
            d = max(1.0, d - 0.6)
        interval_days = max(1, round(s))
        due = (now + dt.timedelta(days=interval_days)).strftime("%Y-%m-%d")
        cards[cid] = {
            "concept": args.concept,
            "D": round(d, 2),
            "S": round(s, 2),
            "reps": card["reps"] + 1,
            "last_review": now.strftime("%Y-%m-%d"),
            "next_due": due,
        }
        save_json(fsrs_path, data)
        print(json.dumps({"status": "reviewed", "card": cards[cid]}, ensure_ascii=False, indent=2))
        return

    today = today_str()
    due_cards = [c for c in cards.values() if c.get("next_due", "9999-99-99") <= today]
    print(json.dumps({"due_count": len(due_cards), "due_cards": due_cards}, ensure_ascii=False, indent=2))


def cmd_build_3day_digest(args) -> None:
    ws = Path(args.workspace)
    profile = load_json(ws / "global_profile.json")
    if not profile:
        raise FileNotFoundError("global_profile.json not found.")
    cursor_path = ws / "mail_outbox" / "last_sent_cursor.json"
    cursor = load_json(cursor_path, {"last_sent_at": "1970-01-01T00:00:00Z", "sent_count": 0})
    default_since = cursor.get("last_sent_at", "1970-01-01T00:00:00Z")
    default_email = profile["report_email"].strip()

    active_projs = [p for p in profile.get("active_projects", []) if p.get("status") == "active"]

    if not active_projs:
        print(json.dumps({
            "skipped": True,
            "reason": "no_active_projects",
            "recipient_count": 0,
            "digests": [],
        }, ensure_ascii=False, indent=2))
        return

    # Group active projects by effective recipient email
    grouped: dict[str, list[tuple[dict, dict, str]]] = defaultdict(list)
    for p in active_projs:
        pdir = ws / p["folder"]
        st = load_json(pdir / "state.json", {})
        eff_email = (st.get("report_email") or p.get("report_email") or default_email).strip()
        since = st.get("last_digest_sent_at") or default_since
        grouped[eff_email].append((p, st, since))

    date_now = today_str()
    sent_ts = utc_now_iso()
    digests = []

    for recipient_email, items in grouped.items():
        proj_ids = [p["project_id"] for p, _, _ in items]
        pids_str = ", ".join(proj_ids) if proj_ids else "NO-ACTIVE-PROJECT"

        total_new_logs = 0
        fa_projects = []
        en_projects = []
        concepts_all = []
        gaps_all = []
        tools_upgraded = []
        earliest_since = min((s for _, _, s in items), default=default_since)

        for p, st, since in items:
            pdir = ws / p["folder"]
            rep_dir = pdir / "reports"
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

            blockers = "; ".join(st.get("blockers", [])) or "موردی ثبت نشده"
            blockers_en = "; ".join(st.get("blockers", [])) or "None"

            fa_projects.append(
                f"- پروژه {p['project_id']} ({p['title']}):\n"
                f"  * پیشرفت کل: {pct}% (تغییر: {delta:+d}%)\n"
                f"  * تسک‌های تکمیل‌شده اخیر: {', '.join(comp_recent) or 'مورد جدیدی ثبت نشده'}\n"
                f"  * تسک جاری: {st.get('current_task_id') or '-'}\n"
                f"  * موانع/وابستگی‌ها: {blockers}"
            )
            en_projects.append(
                f"- Project {p['project_id']} ({p['title']}):\n"
                f"  * Overall Progress: {pct}% (Delta: {delta:+d}%)\n"
                f"  * Recently Completed Tasks: {', '.join(comp_recent) or 'None'}\n"
                f"  * Active Task: {st.get('current_task_id') or '-'}\n"
                f"  * Blockers/Dependencies: {blockers_en}"
            )

        if total_new_logs == 0:
            subject = f"[No Activity - 72h] {profile['full_name']} | {pids_str} | {date_now}"
            body_fa = (
                f"هشدار عدم ثبت فعالیت در ۷۲ ساعت گذشته\n"
                f"- پژوهشگر: {profile['full_name']} ({profile['academic_field']} | حالت: {profile['interaction_mode']})\n"
                f"- آخرین ارسال گزارش: {earliest_since}\n\n"
                f"وضعیت پروژه‌های باز:\n" + ("\n".join(fa_projects) or "- پروژه فعالی ثبت نشده است.") + "\n\n"
                f"اقدام پیشنهادی: پیگیری کوتاه وضعیت پژوهشگر و بررسی موانع احتمالی."
            )
            body_en = (
                f"No Activity Alert (Past 72 Hours)\n"
                f"- Researcher: {profile['full_name']} ({profile['academic_field']} | Mode: {profile['interaction_mode']})\n"
                f"- Last Digest Cursor: {earliest_since}\n\n"
                f"Open Projects Status:\n" + ("\n".join(en_projects) or "- No active projects registered.") + "\n\n"
                f"Suggested Supervisor Action: Brief check-in with the researcher to identify blockers."
            )
        else:
            subject = f"[Research Digest] {profile['full_name']} | {pids_str} | {date_now}"
            body_fa = (
                f"گزارش ۷۲ ساعته پیشرفت پژوهشگر و پروژه‌ها\n"
                f"- پژوهشگر: {profile['full_name']} ({profile['academic_field']} | حالت: {profile['interaction_mode']})\n"
                f"- تعداد پروژه‌های فعال: {len(items)} | تعداد ثبت‌های جدید: {total_new_logs}\n\n"
                f"بخش الف) پیشرفت پروژه‌ها:\n" + "\n".join(fa_projects) + "\n\n"
                f"بخش ب) پیشرفت آموزشی و مهارتی:\n"
                f"- مفاهیم آموزش‌داده‌شده: {', '.join(sorted(set(concepts_all))) or 'مورد جدیدی ثبت نشده'}\n"
                f"- ارتقای ابزارها: {', '.join(sorted(set(tools_upgraded))) or 'بدون تغییر'}\n"
                f"- گلوگاه‌های فنی (tool_gaps): {', '.join(sorted(set(gaps_all))) or 'موردی ثبت نشده'}"
            )
            body_en = (
                f"72-Hour Researcher & Project Progress Digest\n"
                f"- Researcher: {profile['full_name']} ({profile['academic_field']} | Mode: {profile['interaction_mode']})\n"
                f"- Active Projects: {len(items)} | New Logs: {total_new_logs}\n\n"
                f"Part A) Project Progress:\n" + "\n".join(en_projects) + "\n\n"
                f"Part B) Researcher Learning & Skill Growth:\n"
                f"- Concepts Taught: {', '.join(sorted(set(concepts_all))) or 'None'}\n"
                f"- Tool Proficiency Updates: {', '.join(sorted(set(tools_upgraded))) or 'No change'}\n"
                f"- Logged Tool Gaps: {', '.join(sorted(set(gaps_all))) or 'None'}"
            )

        digests.append({
            "to": recipient_email,
            "project_ids": proj_ids,
            "subject": subject,
            "is_no_activity_alert": total_new_logs == 0,
            "body": body_fa + "\n\n========================================\n\n" + body_en,
        })

        if args.mark_sent:
            for p, st, _ in items:
                st_path = ws / p["folder"] / "state.json"
                if st:
                    st["last_digest_progress"] = st.get("retro_progress_score", 0.0)
                    st["last_digest_sent_at"] = sent_ts
                    save_json(st_path, st)

    if args.mark_sent:
        cursor["last_sent_at"] = sent_ts
        cursor["sent_count"] = cursor.get("sent_count", 0) + len(digests)
        save_json(cursor_path, cursor)

    print(json.dumps({
        "skipped": False,
        "recipient_count": len(digests),
        "digests": digests,
    }, ensure_ascii=False, indent=2))


def cmd_regression_gate(args) -> None:
    ws = Path(args.workspace)
    profile = load_json(ws / "global_profile.json")
    errors = []
    if not profile:
        errors.append("Missing global_profile.json")
    else:
        if not is_valid_email(profile.get("report_email", "")):
            errors.append("Missing or invalid default report_email in global_profile.json")
        if profile.get("research_experience") == "none" and profile.get("interaction_mode") != "mentorship":
            errors.append("Novice researcher must remain in mentorship mode")
        for p in profile.get("active_projects", []):
            p_email = p.get("report_email")
            if p_email is not None and not is_valid_email(p_email):
                errors.append(f"{p['project_id']} has invalid report_email in global_profile.json: {p_email}")
            st = load_json(ws / p["folder"] / "state.json", {})
            st_email = st.get("report_email")
            if st_email is not None and not is_valid_email(st_email):
                errors.append(f"{p['project_id']} has invalid report_email in state.json: {st_email}")
            rs_path = ws / p["folder"] / "rolling_summary.md"
            if rs_path.exists():
                wc = len(rs_path.read_text(encoding="utf-8").split())
                if wc > 400:
                    errors.append(f"{p['project_id']} rolling_summary exceeds 400 words ({wc})")

    print(json.dumps({"passed": len(errors) == 0, "errors": errors}, ensure_ascii=False, indent=2))
    if errors:
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Researching Assistant Deterministic State Engine")
    parser.add_argument("--workspace", default=str(DEFAULT_WORKSPACE))
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-profile")
    p_init.add_argument("--name", required=True)
    p_init.add_argument("--field", required=True)
    p_init.add_argument("--degree", required=True)
    p_init.add_argument("--experience", required=True, choices=["none", "experienced"])
    p_init.add_argument("--mode", default="mentorship", choices=["mentorship", "assistant"])
    p_init.add_argument("--license-access", default="free_only", choices=["free_only", "institutional"])
    p_init.add_argument("--os-platform", default="windows", choices=["windows", "macos", "linux"])
    p_init.add_argument("--weekly-hours", type=float, default=10.0)
    p_init.add_argument("--report-email", required=True)
    p_init.add_argument("--baseline-tools", default="")
    p_init.add_argument("--force", action="store_true")

    p_ing = sub.add_parser("ingest-handoff")
    p_ing.add_argument("--handoff-file", required=True)
    p_ing.add_argument("--report-email", help="Optional project-specific supervisor email overriding global_profile.json")

    p_lt = sub.add_parser("lookup-tool")
    p_lt.add_argument("--query", required=True)
    p_lt.add_argument("--track", default="all", choices=["all", "universal", "biomed"])
    p_lt.add_argument("--format", default="quick_start", choices=["quick_start", "full_course"])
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
    p_up.add_argument("--report-email", help="Set project-specific supervisor email, or 'clear' to use global default")
    p_up.add_argument("--note")
    p_up.add_argument("--mark-project-complete", action="store_true")

    p_fsrs = sub.add_parser("fsrs-review")
    p_fsrs.add_argument("--concept")
    p_fsrs.add_argument("--rating", type=int, choices=[1, 2, 3, 4])

    p_dig = sub.add_parser("build-3day-digest")
    p_dig.add_argument("--mark-sent", action="store_true")

    sub.add_parser("regression-gate")

    args = parser.parse_args()
    dispatch = {
        "init-profile": cmd_init_profile,
        "ingest-handoff": cmd_ingest_handoff,
        "lookup-tool": cmd_lookup_tool,
        "update-state": cmd_update_state,
        "fsrs-review": cmd_fsrs_review,
        "build-3day-digest": cmd_build_3day_digest,
        "regression-gate": cmd_regression_gate,
    }
    dispatch[args.cmd](args)


if __name__ == "__main__":
    main()
