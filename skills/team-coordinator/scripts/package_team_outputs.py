#!/usr/bin/env python3
"""Deterministic generator for Team Coordinator.

Creates ``00_Coordinator_Master_Plan.md`` and per-member ZIP packages whose
``02_For_Researching_Assistant.md`` follows Handoff Spec v1.1 (readable by
researching-assistant versions that also accept v1.0).

Standard library only. Input validation is aggregated: every problem found in
the plan JSON is reported in one error instead of failing on the first one.
"""

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guideline_pack  # noqa: E402

SPEC_VERSION = "1.1"

CREDIT_ROLES = {
    "conceptualization",
    "data curation",
    "formal analysis",
    "funding acquisition",
    "investigation",
    "methodology",
    "project administration",
    "resources",
    "software",
    "supervision",
    "validation",
    "visualization",
    "writing - original draft",
    "writing - review & editing",
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def slugify(text: str) -> str:
    """Filesystem-safe slug that preserves non-Latin scripts (e.g. Persian)."""
    s = re.sub(r"[^\w-]+", "_", str(text).strip(), flags=re.UNICODE)
    s = re.sub(r"_+", "_", s).strip("_-")
    return s or "Member"


def md_cell(text) -> str:
    """Escape a value for use inside a Markdown table cell."""
    return str(text).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").strip()


def yaml_value(value) -> str:
    """Render a scalar/list as YAML using JSON quoting (valid YAML flow style).

    JSON string escaping is a subset of YAML double-quoted style, so titles
    containing quotes, colons or Persian text round-trip safely.
    """
    return json.dumps(value, ensure_ascii=False)


def _is_nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _depends_list(task: dict) -> list:
    dep = task.get("depends_on")
    if dep is None or dep == "" or dep == "None":
        return []
    if isinstance(dep, str):
        return [d.strip() for d in dep.split(",") if d.strip() and d.strip() != "None"]
    if isinstance(dep, list):
        return [str(d).strip() for d in dep if str(d).strip()]
    return [str(dep)]


def validate_plan(plan) -> list:
    """Validate a team plan. Returns warnings; raises ValueError listing
    every error found, one per line."""
    errors: list = []
    warnings: list = []

    if not isinstance(plan, dict):
        raise ValueError("Plan JSON must be an object")

    for key in ["project_id", "project_title", "study_type", "primary_guideline",
                "guideline_url", "objectives", "members"]:
        if key not in plan or plan[key] in (None, "", []):
            errors.append(f"missing or empty required key: {key}")

    for key in ["project_id", "project_title", "study_type", "primary_guideline"]:
        if key in plan and not _is_nonempty_str(plan[key]):
            errors.append(f"{key} must be a non-empty string")

    url = plan.get("guideline_url")
    if url is not None:
        parsed = urlparse(url) if isinstance(url, str) else None
        if not parsed or parsed.scheme not in ("http", "https") or not parsed.netloc:
            errors.append(f"guideline_url is not a valid http(s) URL: {url!r}")

    objectives = plan.get("objectives")
    if objectives is not None:
        if not isinstance(objectives, list) or not objectives:
            errors.append("objectives must be a non-empty list of strings")
        elif not all(_is_nonempty_str(o) for o in objectives):
            errors.append("every objective must be a non-empty string")

    report_email = plan.get("report_email")
    if report_email and not (isinstance(report_email, str) and EMAIL_RE.match(report_email.strip())):
        errors.append(f"report_email is not a valid email address: {report_email!r}")

    members = plan.get("members")
    if members is not None and (not isinstance(members, list) or len(members) < 1):
        errors.append("members must be a list with at least 1 member")
        members = []

    seen_slots: set = set()
    seen_task_ids: set = set()
    task_deps: dict = {}

    for idx, m in enumerate(members or [], 1):
        label = f"member #{idx}"
        if not isinstance(m, dict):
            errors.append(f"{label} must be an object")
            continue
        for key in ["slot", "name", "credit_roles", "role_scope", "tasks"]:
            if key not in m or m[key] in (None, "", []):
                errors.append(f"{label} missing or empty required key: {key}")
        slot = m.get("slot")
        if _is_nonempty_str(slot):
            label = f"member {slot}"
            if slot in seen_slots:
                errors.append(f"duplicate member slot: {slot}")
            seen_slots.add(slot)
        elif "slot" in m:
            errors.append(f"{label} slot must be a non-empty string")
        if "name" in m and not _is_nonempty_str(m["name"]):
            errors.append(f"{label} name must be a non-empty string")
        if "role_scope" in m and not _is_nonempty_str(m["role_scope"]):
            errors.append(f"{label} role_scope must be a non-empty string")

        roles = m.get("credit_roles")
        if roles is not None:
            if not isinstance(roles, list) or not roles or not all(_is_nonempty_str(r) for r in roles):
                errors.append(f"{label} credit_roles must be a non-empty list of strings")
            else:
                for role in roles:
                    base = re.sub(r"\s*\((lead|equal|supporting)\)\s*$", "", role.strip(),
                                  flags=re.IGNORECASE).lower()
                    if base not in CREDIT_ROLES:
                        warnings.append(
                            f"{label}: credit role {role!r} is not one of the 14 CRediT roles")

        member_email = m.get("report_email")
        if member_email and not (isinstance(member_email, str)
                                  and EMAIL_RE.match(member_email.strip())):
            errors.append(f"{label} report_email is not a valid email address: {member_email!r}")

        tasks = m.get("tasks")
        if tasks is not None and (not isinstance(tasks, list) or len(tasks) < 1):
            errors.append(f"{label} must have at least 1 task")
            tasks = []
        for t_idx, t in enumerate(tasks or [], 1):
            tlabel = f"{label} task #{t_idx}"
            if not isinstance(t, dict):
                errors.append(f"{tlabel} must be an object")
                continue
            for key in ["task_id", "title", "phase", "deadline", "dod"]:
                if key not in t or t[key] in (None, ""):
                    errors.append(f"{tlabel} missing or empty required key: {key}")
            tid = t.get("task_id")
            if _is_nonempty_str(tid):
                tlabel = f"task {tid}"
                if tid in seen_task_ids:
                    errors.append(f"duplicate task_id: {tid}")
                seen_task_ids.add(tid)
                task_deps[tid] = _depends_list(t)
            elif "task_id" in t:
                errors.append(f"{tlabel} task_id must be a non-empty string")
            for key in ["title", "deadline", "dod"]:
                if key in t and not _is_nonempty_str(t[key]):
                    errors.append(f"{tlabel} {key} must be a non-empty string")
            if "phase" in t and not (_is_nonempty_str(t["phase"])
                                     or isinstance(t["phase"], (int, float))):
                errors.append(f"{tlabel} phase must be a string or number")
            for key in ["suggested_tools", "substeps", "guideline_items"]:
                if key in t and t[key] is not None:
                    if not isinstance(t[key], list) or not all(
                            isinstance(x, str) for x in t[key]):
                        errors.append(f"{tlabel} {key} must be a list of strings")
            dep = t.get("depends_on")
            if dep is not None and not isinstance(dep, (str, list)):
                errors.append(f"{tlabel} depends_on must be a string or list of task_ids")

    for tid, deps in task_deps.items():
        for dep in deps:
            if dep == tid:
                errors.append(f"task {tid} depends on itself")
            elif dep not in seen_task_ids:
                errors.append(f"task {tid} depends_on unknown task_id: {dep}")

    visiting, visited = set(), set()

    def visit(node, trail):
        if node in visited:
            return
        if node in visiting:
            errors.append("dependency cycle detected: " + " -> ".join(trail + [node]))
            return
        visiting.add(node)
        for dep in task_deps.get(node, []):
            if dep in task_deps:
                visit(dep, trail + [node])
        visiting.discard(node)
        visited.add(node)

    for tid in list(task_deps):
        visit(tid, [])

    guideline_id = plan.get("guideline_id")
    if guideline_id is not None:
        if not _is_nonempty_str(guideline_id):
            errors.append("guideline_id must be a non-empty string")
        else:
            try:
                packs = guideline_pack.load_packs()
            except (OSError, json.JSONDecodeError, KeyError) as exc:
                errors.append(f"cannot load guideline packs: {exc}")
                packs = {}
            pack = packs.get(guideline_id)
            if pack is None and packs:
                errors.append(
                    f"unknown guideline_id {guideline_id!r}; available: "
                    f"{sorted(packs)}")
            elif pack is not None:
                valid_ids = {item["id"] for item in pack["items"]}
                for m in members or []:
                    if not isinstance(m, dict):
                        continue
                    for t in m.get("tasks", []) or []:
                        if not isinstance(t, dict):
                            continue
                        for item_id in t.get("guideline_items", []) or []:
                            if item_id not in valid_ids:
                                errors.append(
                                    f"task {t.get('task_id')} guideline_items "
                                    f"references unknown {pack['name']} "
                                    f"item: {item_id}")

    if errors:
        raise ValueError("Invalid team plan:\n- " + "\n- ".join(errors))
    return warnings


def render_master_plan(plan: dict) -> str:
    lines = [
        f"# Coordinator Master Plan: {plan['project_id']}",
        "",
        f"- **Project Title:** {plan['project_title']}",
        f"- **Study Type:** {plan['study_type']}",
        f"- **Primary Guideline:** [{plan['primary_guideline']}]({plan['guideline_url']})",
        f"- **Team Size:** {len(plan['members'])}",
    ]
    if plan.get("report_email"):
        lines.append(f"- **Default Report Email:** `{plan['report_email']}`")
    lines.extend(["", "## Objectives", ""])
    for obj in plan["objectives"]:
        lines.append(f"- {obj}")

    lines.extend([
        "",
        "## CRediT Role Allocation & Team Matrix",
        "",
        "| Slot | Researcher | CRediT Roles | Assigned Tasks | Handoff Dependencies |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ])
    for m in plan["members"]:
        tids = ", ".join(t["task_id"] for t in m["tasks"])
        roles = ", ".join(m["credit_roles"])
        deps = m.get("handoff_dependencies", "None")
        lines.append(
            f"| {md_cell(m['slot'])} | {md_cell(m['name'])} | {md_cell(roles)} "
            f"| {md_cell(tids)} | {md_cell(deps)} |")

    lines.extend(["", "## Full Project WBS & Deliverables", ""])
    for m in plan["members"]:
        lines.append(f"### {m['slot']} - {m['name']}")
        lines.append("")
        for t in m["tasks"]:
            deps = ", ".join(_depends_list(t)) or "None"
            lines.append(
                f"- **{t['task_id']} | {t['title']}** (Phase {t['phase']}, "
                f"Deadline: {t['deadline']}, Depends On: {deps}) -> DoD: {t['dod']}")
        lines.append("")

    guideline_id = plan.get("guideline_id")
    if guideline_id:
        pack = guideline_pack.load_packs().get(guideline_id)
        if pack is not None:
            lines.append(guideline_pack.render_checklist_markdown(pack, plan))
    return "\n".join(lines).strip() + "\n"


def render_action_guide(plan: dict, m: dict) -> str:
    lines = [
        f"# راهنمای اجرایی پژوهشگر | Researcher Action Guide ({plan['project_id']})",
        "",
        f"- **پژوهشگر / Researcher:** {m['name']} ({m['slot']})",
        f"- **عنوان پروژه / Project Title:** {plan['project_title']}",
        f"- **نوع مطالعه و گایدلاین مرجع:** {plan['study_type']} | "
        f"[{plan['primary_guideline']}]({plan['guideline_url']})",
        f"- **نقش‌های استاندارد (CRediT):** {', '.join(m['credit_roles'])}",
        f"- **محدوده مسئولیت (Role Scope):** {m['role_scope']}",
        f"- **وابستگی به هم‌تیمی‌ها (Dependencies):** {m.get('handoff_dependencies', 'None')}",
        "",
        "## اهداف کلان پروژه (Project Objectives)",
        "",
    ]
    for obj in plan["objectives"]:
        lines.append(f"- {obj}")

    lines.extend(["", "## تسک‌های محول‌شده با جزئیات اجرایی (Assigned Tasks)", ""])
    for t in m["tasks"]:
        deps = ", ".join(_depends_list(t)) or "None"
        lines.extend([
            f"### {t['task_id']} | {t['title']}",
            "",
            f"- **فاز پروژه (Phase):** {t['phase']}",
            f"- **ددلاین (Deadline):** {t['deadline']}",
            f"- **پیش‌نیاز / وابستگی (Depends On):** {deps}",
            f"- **ابزارهای پیشنهادی (Suggested Tools):** "
            f"{', '.join(t.get('suggested_tools', [])) or 'N/A'}",
            f"- **معیار اتمام (Definition of Done):** {t['dod']}",
            "",
        ])
        if t.get("guideline_items"):
            lines.extend([
                f"- **آیتم‌های گایدلاین (Guideline Items):** "
                f"{', '.join(t['guideline_items'])}",
                "",
            ])
        lines.extend([
            "**گام‌های دقیق اجرایی (Actionable Substeps):**",
            "",
        ])
        substeps = t.get("substeps") or ["Execute task according to the primary guideline."]
        for i, step in enumerate(substeps, 1):
            lines.append(f"{i}. {step}")
        lines.append("")

    lines.extend([
        "## نحوه شروع کار با اسکیل Researching Assistant",
        "",
        "1. فایل دوم داخل همین بسته ZIP به نام `02_For_Researching_Assistant.md` را "
        "مستقیماً در چت اسکیل `researching-assistant` آپلود کنید.",
        "2. اسکیل به‌صورت خودکار پوشه اختصاصی این پروژه را می‌سازد و برای هر تسک، "
        "آموزش روش‌شناسی و کار با نرم‌افزارها را ارائه می‌دهد.",
        "3. یادآوری مهم: کل نگارش و اجرای علمی پروژه بر عهده شماست؛ اسکیل فقط نقش "
        "منتورینگ، آموزش ابزار و ثبت گزارش پیشرفت دارد. گزارش خودکار پیشرفت به "
        "سوپروایزر فقط با رضایت صریح شما فعال می‌شود و هر وقت بخواهید قابل توقف است.",
        "",
    ])
    return "\n".join(lines)


def render_assistant_handoff(plan: dict, m: dict) -> str:
    tools_set = []
    for t in m["tasks"]:
        for tool in t.get("suggested_tools", []):
            if tool not in tools_set:
                tools_set.append(tool)
    obj_str = " | ".join(plan["objectives"])
    report_email = (m.get("report_email") or plan.get("report_email") or "").strip()

    lines = [
        "---",
        f"spec_version: {yaml_value(SPEC_VERSION)}",
        f"project_id: {yaml_value(plan['project_id'])}",
        f"project_title: {yaml_value(plan['project_title'])}",
        f"study_type: {yaml_value(plan['study_type'])}",
        f"primary_guideline: {yaml_value(plan['primary_guideline'])}",
        f"guideline_url: {yaml_value(plan['guideline_url'])}",
        f"assigned_researcher_slot: {yaml_value(m['slot'])}",
        f"credit_roles: {yaml_value(m['credit_roles'])}",
        f"recommended_tools: {yaml_value(tools_set)}",
        f"total_tasks: {len(m['tasks'])}",
    ]
    if report_email:
        lines.append(f"report_email: {yaml_value(report_email)}")
    lines.extend([
        "---",
        "",
        "# Project Brief (Compact Context for Assistant)",
        "",
        f"- **Objective:** {obj_str}",
        f"- **Role Scope:** {m['role_scope']}",
        f"- **Handoff Dependencies:** {m.get('handoff_dependencies', 'None')}",
        "",
        "# Assigned Tasks",
        "",
    ])
    for t in m["tasks"]:
        deps = ", ".join(_depends_list(t)) or "None"
        lines.extend([
            f"## {t['task_id']} | {t['title']}",
            "",
            f"- **Phase:** {t['phase']}",
            f"- **Depends On:** {deps}",
            f"- **DoD:** {t['dod']}",
            f"- **Suggested Tools:** {', '.join(t.get('suggested_tools', [])) or 'N/A'}",
            f"- **Deadline:** {t['deadline']}",
            "",
        ])
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate Coordinator Master Plan and per-researcher ZIP packages.")
    parser.add_argument("--plan-json", required=True, help="Path to structured team plan JSON")
    parser.add_argument("--out-dir", required=True,
                        help="Output directory for Master Plan and ZIP files")
    args = parser.parse_args(argv)

    try:
        plan = json.loads(Path(args.plan_json).read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(json.dumps({"error": f"plan file not found: {args.plan_json}"},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    except json.JSONDecodeError as exc:
        print(json.dumps({"error": f"plan file is not valid JSON: {exc}"},
                         ensure_ascii=False), file=sys.stderr)
        return 1

    try:
        warnings = validate_plan(plan)
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    master_path = out_dir / "00_Coordinator_Master_Plan.md"
    master_path.write_text(render_master_plan(plan), encoding="utf-8")

    created_zips = []
    used_names: set = set()
    pid_slug = slugify(plan["project_id"])

    for m in plan["members"]:
        zip_name = f"{pid_slug}_{slugify(m['slot'])}_{slugify(m['name'])}.zip"
        base, suffix = zip_name[:-4], 2
        while zip_name in used_names:
            zip_name = f"{base}-{suffix}.zip"
            suffix += 1
        used_names.add(zip_name)
        zip_path = out_dir / zip_name

        guide_md = render_action_guide(plan, m)
        handoff_md = render_assistant_handoff(plan, m)

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("01_Researcher_Action_Guide.md", guide_md.encode("utf-8"))
            zf.writestr("02_For_Researching_Assistant.md", handoff_md.encode("utf-8"))
        created_zips.append(str(zip_path))

    print(json.dumps({
        "status": "packaged",
        "spec_version": SPEC_VERSION,
        "master_plan": str(master_path),
        "member_zips": created_zips,
        "warnings": warnings,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
