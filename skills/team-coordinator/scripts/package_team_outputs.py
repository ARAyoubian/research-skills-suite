#!/usr/bin/env python3
"""Deterministic generator for Team Coordinator: creates 00_Coordinator_Master_Plan.md and per-member ZIP packages."""

import argparse
import json
import re
import zipfile
from pathlib import Path


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", text.strip())
    return s.strip("_") or "Member"


def validate_plan(plan: dict) -> None:
    req_top = ["project_id", "project_title", "study_type", "primary_guideline", "guideline_url", "objectives", "members"]
    missing = [k for k in req_top if k not in plan or not plan[k]]
    if missing:
        raise ValueError(f"Plan JSON missing required keys: {missing}")
    if not isinstance(plan["members"], list) or len(plan["members"]) < 1:
        raise ValueError("Plan must contain at least 1 member")
    for idx, m in enumerate(plan["members"], 1):
        for k in ["slot", "name", "credit_roles", "role_scope", "tasks"]:
            if k not in m:
                raise ValueError(f"Member #{idx} missing required key: {k}")
        if not isinstance(m["tasks"], list) or len(m["tasks"]) < 1:
            raise ValueError(f"Member {m['slot']} must have at least 1 task")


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
    lines.extend([
        "",
        "## Objectives",
        "",
    ])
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
        lines.append(f"| {m['slot']} | {m['name']} | {roles} | {tids} | {deps} |")

    lines.extend(["", "## Full Project WBS & Deliverables", ""])
    for m in plan["members"]:
        lines.append(f"### {m['slot']} - {m['name']}")
        lines.append("")
        for t in m["tasks"]:
            lines.append(
                f"- **{t['task_id']} | {t['title']}** (Phase {t['phase']}, Deadline: {t['deadline']}, "
                f"Depends On: {t.get('depends_on', 'None')}) -> DoD: {t['dod']}"
            )
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def render_action_guide(plan: dict, m: dict) -> str:
    lines = [
        f"# راهنمای اجرایی پژوهشگر | Researcher Action Guide ({plan['project_id']})",
        "",
        f"- **پژوهشگر / Researcher:** {m['name']} ({m['slot']})",
        f"- **عنوان پروژه / Project Title:** {plan['project_title']}",
        f"- **نوع مطالعه و گایدلاین مرجع:** {plan['study_type']} | [{plan['primary_guideline']}]({plan['guideline_url']})",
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
        lines.extend([
            f"### {t['task_id']} | {t['title']}",
            "",
            f"- **فاز پروژه (Phase):** {t['phase']}",
            f"- **ددلاین (Deadline):** {t['deadline']}",
            f"- **پیش‌نیاز / وابستگی (Depends On):** {t.get('depends_on', 'None')}",
            f"- **ابزارهای پیشنهادی (Suggested Tools):** {', '.join(t.get('suggested_tools', [])) or 'N/A'}",
            f"- **معیار اتمام (Definition of Done):** {t['dod']}",
            "",
            "**گام‌های دقیق اجرایی (Actionable Substeps):**",
            "",
        ])
        for step in t.get("substeps", ["Execute task according to the primary guideline."]):
            lines.append(f"1. {step}")
        lines.append("")

    lines.extend([
        "## نحوه شروع کار با اسکیل Researching Assistant",
        "",
        "1. فایل دوم داخل همین بسته ZIP به نام `02_For_Researching_Assistant.md` را مستقیماً در چت اسکیل `researching-assistant` آپلود کنید.",
        "2. اسکیل به‌صورت خودکار پوشه اختصاصی این پروژه را می‌سازد و برای هر تسک، آموزش روش‌شناسی و کار با نرم‌افزارها را ارائه می‌دهد.",
        "3. یادآوری مهم: کل نگارش و اجرای علمی پروژه بر عهده شماست؛ اسکیل فقط نقش منتورینگ، آموزش ابزار و ثبت گزارش پیشرفت دارد.",
        "",
    ])
    return "\n".join(lines)


def render_assistant_handoff(plan: dict, m: dict) -> str:
    tools_set = []
    for t in m["tasks"]:
        for tool in t.get("suggested_tools", []):
            if tool not in tools_set:
                tools_set.append(tool)
    roles_yaml = ", ".join(f'"{r}"' for r in m["credit_roles"])
    tools_yaml = ", ".join(f'"{t}"' for t in tools_set)
    obj_str = " | ".join(plan["objectives"])
    report_email = (m.get("report_email") or plan.get("report_email") or "").strip()

    lines = [
        "---",
        'spec_version: "1.0"',
        f'project_id: "{plan["project_id"]}"',
        f'project_title: "{plan["project_title"]}"',
        f'study_type: "{plan["study_type"]}"',
        f'primary_guideline: "{plan["primary_guideline"]}"',
        f'guideline_url: "{plan["guideline_url"]}"',
        f'assigned_researcher_slot: "{m["slot"]}"',
        f"credit_roles: [{roles_yaml}]",
        f"recommended_tools: [{tools_yaml}]",
        f"total_tasks: {len(m['tasks'])}",
    ]
    if report_email:
        lines.append(f'report_email: "{report_email}"')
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
        lines.extend([
            f"## {t['task_id']} | {t['title']}",
            "",
            f"- **Phase:** {t['phase']}",
            f"- **Depends On:** {t.get('depends_on', 'None')}",
            f"- **DoD:** {t['dod']}",
            f"- **Suggested Tools:** {', '.join(t.get('suggested_tools', [])) or 'N/A'}",
            f"- **Deadline:** {t['deadline']}",
            "",
        ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Generate Coordinator Master Plan and per-researcher ZIP packages.")
    parser.add_argument("--plan-json", required=True, help="Path to structured team plan JSON")
    parser.add_argument("--out-dir", required=True, help="Output directory for Master Plan and ZIP files")
    args = parser.parse_args()

    plan = json.loads(Path(args.plan_json).read_text(encoding="utf-8"))
    validate_plan(plan)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    master_path = out_dir / "00_Coordinator_Master_Plan.md"
    master_path.write_text(render_master_plan(plan), encoding="utf-8")

    created_zips = []
    pid_slug = slugify(plan["project_id"])

    for m in plan["members"]:
        slot_slug = slugify(m["slot"])
        name_slug = slugify(m["name"])
        zip_name = f"{pid_slug}_{slot_slug}_{name_slug}.zip"
        zip_path = out_dir / zip_name

        guide_md = render_action_guide(plan, m)
        handoff_md = render_assistant_handoff(plan, m)

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("01_Researcher_Action_Guide.md", guide_md.encode("utf-8"))
            zf.writestr("02_For_Researching_Assistant.md", handoff_md.encode("utf-8"))
        created_zips.append(str(zip_path))

    print(json.dumps({
        "status": "packaged",
        "master_plan": str(master_path),
        "member_zips": created_zips
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
