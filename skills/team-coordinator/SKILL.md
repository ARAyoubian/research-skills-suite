---
name: team-coordinator
description: Research project architect and team coordinator skill that turns a research title, objectives, and team size into a guideline-compliant zero-to-100 Work Breakdown Structure (EQUATOR Network, PRISMA 2020, STROBE, CONSORT/SPIRIT 2025, TRIPOD+AI, OSF/FAIR) and CRediT role allocation. Generates 00_Coordinator_Master_Plan.md plus an individual ZIP archive for each participating researcher containing 01_Researcher_Action_Guide.md and a machine-readable 02_For_Researching_Assistant.md (Handoff Spec v1.0) compatible with researching-assistant. Use when planning a research project, dividing tasks among team members, creating researcher task packages, or mentioning team-coordinator, هماهنگ‌کننده تیم پژوهش, تقسیم وظایف پژوهش, or طرح‌ریزی پروژه پژوهشی.
---

# Team Coordinator

Designs end-to-end research project roadmaps grounded in authoritative guidelines, allocates contributor roles fairly across team members, and packages tailored Markdown task guides and Handoff Spec v1.0 files into individual ZIP archives ready for `researching-assistant`.

## When to Use

- Starting a new research project from a title and objectives.
- Mapping a study design to authoritative reporting guidelines and WBS phases.
- Dividing responsibilities across 1 to N participating researchers using CRediT roles.
- Producing per-researcher ZIP packages compatible with `researching-assistant`.

## Step 1: Collect Project Scope & Team Roster

If not already provided in the user prompt, ask concisely in one turn for:

- **Project Title & Core Objectives:** What the study aims to answer or build.
- **Study Type & Timeline:** Optional (infer the best study type if unspecified, and propose a realistic timeline).
- **Number of Participating Researchers:** Plus optional names, experience level (`novice` or `experienced`), and special strengths (e.g., statistics, coding, literature screening).

## Step 2: Select Authoritative Guideline & Build WBS

1. Read `references/guidelines_playbooks.md` and select the cached playbook matching the study type (`PRISMA 2020`, `STROBE`, `CONSORT/SPIRIT 2025`, `TRIPOD+AI 2024`, `CLAIM`, `COREQ/SRQR`, or `OSF/FAIR`).
2. If the study design is outside the cached playbooks (such as `ARRIVE`, `CHEERS`, `SQUIRE`, or domain-specific engineering standards), search and cite the canonical guideline from the [EQUATOR Network Library](https://equator-network.org/reporting-guidelines/) or official methodology portals before building the WBS.
3. Enforce real research dependencies (ethics/IRB approval before data collection, protocol registration before final analysis, dual independent screening in systematic reviews with 2+ members).

## Step 3: Allocate CRediT Roles & Detailed Tasks

1. Read `references/credit_role_matrix.md` and map each member to transparent CRediT roles (`lead`, `equal`, `supporting`).
2. Break the WBS into concrete tasks (`T-01`, `T-02`, ...) assigned to specific members. Every task must include:
   - Phase number and realistic deadline
   - Explicit actionable substeps so the researcher knows exactly what to execute
   - Recommended tools aligned with `researching-assistant` (e.g., Zotero, Rayyan, G*Power, Python, R, Jamovi, Git, OSF)
   - Clear Definition of Done (`dod`) and inter-member dependencies (`depends_on`)

## Step 4: Validate & Package Outputs Deterministically

1. Read `references/handoff_spec_v1.md` to confirm all required Handoff Spec v1.0 fields.
2. Write the structured team plan JSON to `artifacts/file_generation/ttl=63d/intermediate/team_plan.json`.
3. Run `python3 scripts/package_team_outputs.py --plan-json artifacts/file_generation/ttl=63d/intermediate/team_plan.json --out-dir artifacts/file_generation/ttl=63d/output/team_packages`.
4. Verify the script created:
   - `00_Coordinator_Master_Plan.md` (full team CRediT matrix, WBS, and dependency overview for the PI/coordinator).
   - One individual ZIP archive per researcher (`<project_id>_Member0X_<Name>.zip`) containing exactly two Markdown files: `01_Researcher_Action_Guide.md` and `02_For_Researching_Assistant.md`.
5. Present `00_Coordinator_Master_Plan.md` and every researcher ZIP archive to the user via `google:show_file`.

## Gotchas

- Never put two researchers' files into the same ZIP; every participating researcher must receive their own standalone ZIP archive.
- Never omit required YAML frontmatter keys in `02_For_Researching_Assistant.md`, or `researching-assistant` ingestion will fail validation.
- Keep `02_For_Researching_Assistant.md` compact so it fits within `researching-assistant`'s strict token budget; put rich human-facing explanations in `01_Researcher_Action_Guide.md`.
