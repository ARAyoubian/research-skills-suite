#!/usr/bin/env python3
"""Guideline packs: item-by-item reporting-guideline mappings.

Each pack in ``references/guidelines/<guideline_id>.json`` maps every item
and lettered subitem of an official checklist (PRISMA 2020, TRIPOD+AI,
STROBE, CLAIM 2024, CONSORT 2025) to a Team Coordinator task, CRediT
role(s), definition of done, delivery evidence, applicability condition,
common novice error and a curriculum module. Appraisal packs
(``pack_type: "appraisal"``, currently QUADAS-3) map every phase, domain
and signaling element of the official tool the same way, plus the
official ``judgment_options`` and a ``rationale_requirement`` per record,
because an appraisal judgment without a recorded justification is not
done. Requirement texts are faithful paraphrases; the official
checklist/tool (linked in each pack) remains authoritative.

Commands:
  validate   Validate all packs (coverage, unique IDs, complete fields,
             valid phase/CRediT/module references). Exit 1 on any error.
  coverage   Print per-guideline coverage counts as JSON.
  checklist  Build a per-project guideline checklist from a team plan
             JSON: each item is ``assigned`` (with owner slot + task_id)
             when a plan task lists it in ``guideline_items``, otherwise
             ``unassigned``. Prints Markdown.

Standard library only.
"""

import argparse
import json
import sys
from pathlib import Path

PHASES = {"framing", "protocol", "data", "analysis", "reporting", "sharing"}

CREDIT_ROLES = {
    "Conceptualization", "Data curation", "Formal analysis",
    "Funding acquisition", "Investigation", "Methodology",
    "Project administration", "Resources", "Software", "Supervision",
    "Validation", "Visualization", "Writing - original draft",
    "Writing - review & editing",
}

CURRICULUM_MODULES = {
    "mod-question-protocol", "mod-search-screening",
    "mod-data-extraction-bias", "mod-observational-design",
    "mod-trial-conduct", "mod-prediction-ai",
    "mod-statistics-synthesis", "mod-reporting-writing",
    "mod-ethics-transparency",
}

PACK_TYPES = {"reporting", "appraisal"}

ITEM_FIELDS = [
    "id", "item", "section", "requirement", "phase", "task_title",
    "definition_of_done", "evidence", "applicability", "common_error",
    "curriculum_module",
]

PACK_FIELDS = [
    "guideline_id", "name", "version", "citation", "official_url",
    "checklist_url", "license_note", "declared_item_count",
    "declared_subitem_count", "items",
]

DEFAULT_PACK_DIR = (Path(__file__).resolve().parent.parent
                    / "references" / "guidelines")


def load_packs(pack_dir=DEFAULT_PACK_DIR) -> dict:
    """Load every guideline pack JSON in *pack_dir*, keyed by guideline_id."""
    packs = {}
    for path in sorted(Path(pack_dir).glob("*.json")):
        pack = json.loads(path.read_text(encoding="utf-8"))
        packs[pack["guideline_id"]] = pack
    return packs


def validate_pack(pack: dict) -> list:
    """Return a list of validation errors for one pack (empty = valid)."""
    errors = []
    gid = pack.get("guideline_id", "<unknown>")
    pack_type = pack.get("pack_type", "reporting")
    if pack_type not in PACK_TYPES:
        errors.append(f"{gid}: invalid pack_type {pack_type!r}")
    for field in PACK_FIELDS:
        if field not in pack or pack[field] in (None, ""):
            errors.append(f"{gid}: missing or empty pack field: {field}")
    items = pack.get("items")
    if not isinstance(items, list) or not items:
        errors.append(f"{gid}: items must be a non-empty list")
        return errors

    seen_ids = set()
    top_level = set()
    subitems = 0
    for idx, item in enumerate(items, 1):
        label = f"{gid} item #{idx}"
        if not isinstance(item, dict):
            errors.append(f"{label}: must be an object")
            continue
        if isinstance(item.get("id"), str) and item["id"].strip():
            label = f"{gid} {item['id']}"
        for field in ITEM_FIELDS:
            if not (isinstance(item.get(field), str) and item[field].strip()):
                errors.append(f"{label}: missing or empty field: {field}")
        if item.get("id") in seen_ids:
            errors.append(f"{label}: duplicate id")
        seen_ids.add(item.get("id"))
        number = str(item.get("item", ""))
        digits = "".join(ch for ch in number if ch.isdigit())
        if digits:
            top_level.add(int(digits))
        if number and number[-1].isalpha():
            subitems += 1
        if item.get("phase") not in PHASES:
            errors.append(f"{label}: invalid phase {item.get('phase')!r}")
        if item.get("curriculum_module") not in CURRICULUM_MODULES:
            errors.append(
                f"{label}: invalid curriculum_module "
                f"{item.get('curriculum_module')!r}")
        roles = item.get("credit_roles")
        if (not isinstance(roles, list) or not roles
                or not all(isinstance(r, str) for r in roles)):
            errors.append(f"{label}: credit_roles must be a non-empty list")
        else:
            for role in roles:
                if role not in CREDIT_ROLES:
                    errors.append(f"{label}: not a CRediT role: {role!r}")
        if pack_type == "appraisal":
            options = item.get("judgment_options")
            if (not isinstance(options, list) or not options
                    or not all(isinstance(o, str) and o.strip()
                               for o in options)):
                errors.append(
                    f"{label}: judgment_options must be a non-empty "
                    f"list of strings (appraisal pack)")
            rationale = item.get("rationale_requirement")
            if not (isinstance(rationale, str) and rationale.strip()):
                errors.append(
                    f"{label}: missing or empty field: "
                    f"rationale_requirement (appraisal pack)")

    declared_items = pack.get("declared_item_count")
    if isinstance(declared_items, int) and len(top_level) != declared_items:
        errors.append(
            f"{gid}: covers {len(top_level)} top-level items, "
            f"declared {declared_items}")
    if isinstance(declared_items, int) and top_level:
        missing = [n for n in range(1, declared_items + 1)
                   if n not in top_level]
        if missing:
            errors.append(f"{gid}: missing top-level items: {missing}")
    declared_sub = pack.get("declared_subitem_count")
    if isinstance(declared_sub, int) and subitems != declared_sub:
        errors.append(
            f"{gid}: covers {subitems} subitems, declared {declared_sub}")
    return errors


def coverage_report(packs: dict) -> dict:
    report = {}
    for gid, pack in packs.items():
        items = pack["items"]
        top = {int("".join(c for c in str(i["item"]) if c.isdigit()))
               for i in items}
        sub = sum(1 for i in items if str(i["item"])[-1:].isalpha())
        report[gid] = {
            "name": pack["name"],
            "declared_items": pack["declared_item_count"],
            "covered_items": len(top),
            "declared_subitems": pack["declared_subitem_count"],
            "covered_subitems": sub,
            "records": len(items),
            "coverage_percent": (
                100.0 if len(top) == pack["declared_item_count"]
                and sub == pack["declared_subitem_count"] else
                round(100.0 * len(items)
                      / (pack["declared_item_count"]
                         + pack["declared_subitem_count"]), 1)),
        }
    return report


def build_checklist(pack: dict, plan: dict) -> list:
    """Per-item status rows for a team plan.

    A plan task claims guideline items via ``guideline_items: [ids]``.
    Returns rows: {id, item, section, task_title, status, owner, task_id}.
    """
    claims = {}
    for member in plan.get("members", []):
        for task in member.get("tasks", []):
            for item_id in task.get("guideline_items", []) or []:
                claims.setdefault(item_id, []).append(
                    (member.get("slot", ""), task.get("task_id", "")))
    rows = []
    for item in pack["items"]:
        owners = claims.get(item["id"], [])
        rows.append({
            "id": item["id"],
            "item": item["item"],
            "section": item["section"],
            "task_title": item["task_title"],
            "applicability": item["applicability"],
            "status": "assigned" if owners else "unassigned",
            "owner": ", ".join(slot for slot, _ in owners),
            "task_id": ", ".join(tid for _, tid in owners),
        })
    return rows


def render_checklist_markdown(pack: dict, plan: dict) -> str:
    rows = build_checklist(pack, plan)
    assigned = sum(1 for r in rows if r["status"] == "assigned")
    lines = [
        f"## Guideline Checklist: {pack['name']} "
        f"({assigned}/{len(rows)} items assigned)",
        "",
        f"Item-by-item mapping paraphrased from the official "
        f"{'appraisal tool' if pack.get('pack_type') == 'appraisal' else 'checklist'}: "
        f"{pack['checklist_url']} — the official text is authoritative. "
        f"Items marked *unassigned* have no owning task yet; assign them "
        f"via `guideline_items` on plan tasks or record why they do not "
        f"apply (see Applicability)."
        + (" Each appraisal record also carries its official "
           "`judgment_options` and `rationale_requirement` in the pack; "
           "a judgment is done only with its recorded justification."
           if pack.get("pack_type") == "appraisal" else ""),
        "",
        "| Item | Section | Mapped Task | Status | Owner | Task | Applicability |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in rows:
        def cell(text):
            return str(text).replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {cell(r['item'])} | {cell(r['section'])} "
            f"| {cell(r['task_title'])} | {r['status']} "
            f"| {cell(r['owner']) or '-'} | {cell(r['task_id']) or '-'} "
            f"| {cell(r['applicability'])} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pack-dir", default=str(DEFAULT_PACK_DIR))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    sub.add_parser("coverage")
    checklist = sub.add_parser("checklist")
    checklist.add_argument("--guideline-id", required=True)
    checklist.add_argument("--plan-json", required=True)
    args = parser.parse_args(argv)

    try:
        packs = load_packs(args.pack_dir)
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        print(json.dumps({"error": f"cannot load packs: {exc}"}),
              file=sys.stderr)
        return 1
    if not packs:
        print(json.dumps({"error": f"no packs in {args.pack_dir}"}),
              file=sys.stderr)
        return 1

    if args.command == "validate":
        errors = [e for pack in packs.values() for e in validate_pack(pack)]
        print(json.dumps(
            {"valid": not errors, "errors": errors,
             "coverage": coverage_report(packs)},
            ensure_ascii=False, indent=2))
        return 0 if not errors else 1
    if args.command == "coverage":
        print(json.dumps(coverage_report(packs), ensure_ascii=False,
                         indent=2))
        return 0
    pack = packs.get(args.guideline_id)
    if pack is None:
        print(json.dumps({"error": f"unknown guideline_id "
                                   f"{args.guideline_id!r}; available: "
                                   f"{sorted(packs)}"}), file=sys.stderr)
        return 1
    plan = json.loads(Path(args.plan_json).read_text(encoding="utf-8"))
    print(render_checklist_markdown(pack, plan))
    return 0


if __name__ == "__main__":
    sys.exit(main())
