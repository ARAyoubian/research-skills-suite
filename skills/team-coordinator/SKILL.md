---
name: team-coordinator
description: Research project architect and team coordinator skill that turns a research title, objectives, and team roster into a guideline-aligned Work Breakdown Structure (EQUATOR Network playbooks for PRISMA 2020, STROBE, CONSORT/SPIRIT, TRIPOD+AI, CLAIM, COREQ/SRQR, OSF/FAIR) and CRediT role allocation. Generates 00_Coordinator_Master_Plan.md plus an individual ZIP archive for each participating researcher containing 01_Researcher_Action_Guide.md and a machine-readable 02_For_Researching_Assistant.md (Handoff Spec v1.1) compatible with researching-assistant. Use when planning a research project, dividing tasks among team members, creating researcher task packages, or mentioning team-coordinator, هماهنگ‌کننده تیم پژوهش, تقسیم وظایف پژوهش, or طرح‌ریزی پروژه پژوهشی.
---

# Team Coordinator

Designs end-to-end research project roadmaps aligned with authoritative
reporting guidelines, allocates contributor roles fairly across team members,
and packages tailored Markdown task guides and Handoff Spec v1.1 files into
individual ZIP archives ready for `researching-assistant`.

Note on scope: PRISMA 2020, TRIPOD+AI, STROBE, CLAIM 2024 and CONSORT
2025 have item-by-item guideline packs, and QUADAS-3 has an appraisal
pack (`references/guidelines/*.json`): every checklist item/subitem (or
appraisal phase/domain/signaling element, with official judgment
options and a rationale requirement) is mapped to a task, CRediT
role(s), definition of done, evidence, applicability and curriculum
module, with coverage validated in CI
(`scripts/guideline_pack.py validate`). For those six, build the WBS
from the pack and claim items on tasks via `guideline_items`; the master
plan then renders a per-project checklist with assignment status. Other
playbooks (SPIRIT, COREQ/SRQR) remain phase-level alignment only.
QUADAS-3 supersedes QUADAS-2 (legacy; no separate pack). Say
"guideline-mapped" for the packed guidelines and "guideline-aligned"
for the rest — never "guideline-compliant",
which only the finished manuscript can be.

## When to Use

- Starting a new research project from a title and objectives.
- Mapping a study design to an authoritative reporting guideline and WBS phases.
- Dividing responsibilities across 1 to N participating researchers using CRediT roles.
- Producing per-researcher ZIP packages compatible with `researching-assistant`.

## Step 1: Collect Project Scope & Team Roster

If not already provided in the user prompt, ask concisely in one turn for:

- **Project Title & Core Objectives:** What the study aims to answer or build.
- **Study Type & Timeline:** Optional (infer the best study type if unspecified, and propose a realistic timeline).
- **Number of Participating Researchers:** Plus optional names, experience level (`novice` or `experienced`), and special strengths (e.g., statistics, coding, literature screening).

## Step 2: Select Authoritative Guideline & Build WBS

1. Read `references/guidelines_playbooks.md` and select the cached playbook matching the study type (`PRISMA 2020`, `STROBE`, `CONSORT/SPIRIT`, `TRIPOD+AI 2024`, `CLAIM`, `COREQ/SRQR`, or `OSF/FAIR`). When a pack exists (PRISMA 2020, TRIPOD+AI, STROBE, CLAIM 2024, CONSORT 2025, QUADAS-3 appraisal) also load it (`references/guidelines/<guideline_id>.json`) and set `guideline_id` in the plan JSON.
2. If the study design is outside the cached playbooks (such as `ARRIVE`, `CHEERS`, `SQUIRE`, or domain-specific engineering standards), search and cite the canonical guideline from the [EQUATOR Network Library](https://equator-network.org/reporting-guidelines/) or official methodology portals before building the WBS.
3. Enforce real research dependencies (ethics/IRB approval before data collection, protocol registration before final analysis, dual independent screening in systematic reviews with 2+ members).

## Step 3: Allocate CRediT Roles & Detailed Tasks

1. Read `references/credit_role_matrix.md` and map each member to transparent CRediT roles (`lead`, `equal`, `supporting`).
2. Break the WBS into concrete tasks (`T-01`, `T-02`, ...) assigned to specific members. Every task must include:
   - Phase number and realistic deadline
   - Explicit actionable substeps so the researcher knows exactly what to execute
   - Recommended tools aligned with `researching-assistant` (e.g., Zotero, Rayyan, G*Power, Python, R, Jamovi, Git, OSF)
   - Clear Definition of Done (`dod`) and inter-member dependencies (`depends_on`, as a list of task_ids)
   - When a guideline pack applies: `guideline_items` listing the pack item IDs this task owns (e.g. `["PRISMA-8", "PRISMA-9"]`). Every applicable item must be owned by exactly the task(s) that produce its evidence; items that do not apply stay unassigned and are explained via the pack's applicability note, never silently dropped.

See `examples/team_plan.json` in the repository for a complete valid plan.

## Step 4: Validate & Package Outputs Deterministically

1. Read `references/handoff_spec_v1.md` to confirm all required Handoff Spec v1.1 fields.
2. Write the structured team plan JSON to a working file the user can inspect (e.g. `./output/team_plan.json`).
3. Run `python3 scripts/package_team_outputs.py --plan-json ./output/team_plan.json --out-dir ./output/team_packages`.
   The script validates the whole plan first and reports every problem at once
   (missing task fields, duplicate slots/task_ids, dependency cycles or
   unknown references, invalid emails/URLs); fix all reported errors and re-run.
   Warnings (e.g. a non-CRediT role name) do not block packaging but should be
   surfaced to the user.
4. Verify the script created:
   - `00_Coordinator_Master_Plan.md` (full team CRediT matrix, WBS, and dependency overview for the PI/coordinator).
   - One individual ZIP archive per researcher (`<project_id>_<slot>_<name>.zip`) containing exactly two Markdown files: `01_Researcher_Action_Guide.md` and `02_For_Researching_Assistant.md`.
5. Present `00_Coordinator_Master_Plan.md` and every researcher ZIP archive to the user as downloadable files.

## Gotchas

- Never put two researchers' files into the same ZIP; every participating researcher must receive their own standalone ZIP archive.
- Never omit required YAML frontmatter keys in `02_For_Researching_Assistant.md`, or `researching-assistant` ingestion will fail validation.
- Keep `02_For_Researching_Assistant.md` compact so it fits within `researching-assistant`'s strict token budget; put rich human-facing explanations in `01_Researcher_Action_Guide.md`.
- Persian names and titles are fully supported; do not transliterate them away.

## Platform Mapping

This skill is capability-based and platform-neutral. Where the steps above say
"present files to the user", use whatever file-sharing capability the host
agent provides. The packaging script needs only Python 3.11+ (standard
library); no platform-specific tools or paths are required.
