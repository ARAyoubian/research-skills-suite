# NOETRA Research Skills Suite (`team-coordinator` + `researching-assistant`)

[![License: PolyForm Noncommercial 1.0.0](https://img.shields.io/badge/License-PolyForm_Noncommercial_1.0.0-blue.svg)](./LICENSE)
[![Handoff Spec](https://img.shields.io/badge/Inter--Skill_Contract-Handoff_Spec_v1.0-teal.svg)](./skills/team-coordinator/references/handoff_spec_v1.md)
[![DOI](https://img.shields.io/badge/DOI-Pending_Zenodo_Release-lightgrey.svg)](#citation)

> **Ethical, Zero-Ghostwriting AI Research Coordination & Mentoring Architecture**  
> مجموعه اسکیل‌های هماهنگ مدیریت تیم پژوهش و منتورینگ علمی (بدون شبح‌نویسی)

---

## Overview | معرفی

This repository contains two complementary, deterministic-state AI agent skills designed for academic research teams, principal investigators (PIs), and student researchers:

1. **`team-coordinator` (`skills/team-coordinator/`)**  
   Turns a research title, objectives, and team roster into an authoritative guideline-compliant Work Breakdown Structure (**PRISMA 2020**, **STROBE**, **CONSORT/SPIRIT 2025**, **TRIPOD+AI 2024**, **CLAIM**, **COREQ/SRQR**, **OSF/FAIR**), allocates **CRediT** contributor roles across 1 to N members, and deterministically packages:
   - `00_Coordinator_Master_Plan.md`
   - Individual per-researcher ZIP archives containing `01_Researcher_Action_Guide.md` and `02_For_Researching_Assistant.md` (**Handoff Spec v1.0**).

2. **`researching-assistant` (`skills/researching-assistant/`)**  
   A self-evolving, **0% ghostwriting** research mentor and tool coach that ingests `02_For_Researching_Assistant.md` into isolated parallel project folders, enforces 3-tier lazy context loading, teaches methodology via Socratic scaffolding, coaches 50 research tools (100 curated tutorials), schedules **FSRS** spaced-repetition concept reviews, and dispatches automated bilingual (Persian + English) 72-hour progress digests.

---

## Architecture & Inter-Skill Workflow

```text
[Principal Investigator / Team Lead]
        │
        ▼
  team-coordinator
  ├── Selects EQUATOR / FAIR Playbook
  ├── Allocates CRediT Roles (1..N Members)
  └── Runs package_team_outputs.py
        │
        ├──► 00_Coordinator_Master_Plan.md
        └──► Member0X_<Name>.zip
                ├── 01_Researcher_Action_Guide.md
                └── 02_For_Researching_Assistant.md (Handoff Spec v1.0)
                        │
                        ▼
              researching-assistant
              ├── workspace_manager.py ingest-handoff
              ├── Isolated projects/<project_id>/ state
              ├── Socratic Curriculum + 50-Tool Lookup
              ├── FSRS Concept Review + Skill-V Gate
              └── 72h Bilingual Progress Digest (FA + EN)
```

---

## Repository Structure

```text
.
├── CITATION.cff
├── LICENSE
├── README.md
├── .gitignore
└── skills/
    ├── team-coordinator/
    │   ├── SKILL.md
    │   ├── references/
    │   │   ├── credit_role_matrix.md
    │   │   ├── guidelines_playbooks.md
    │   │   └── handoff_spec_v1.md
    │   └── scripts/
    │       └── package_team_outputs.py
    └── researching-assistant/
        ├── SKILL.md
        ├── references/
        │   ├── curriculum/ (01..05)
        │   ├── tools/tools_catalog.json
        │   ├── email_templates.md
        │   └── evolution_engine.md
        ├── schemas/
        │   └── global_profile.schema.json
        └── scripts/
            └── workspace_manager.py
```

---

## Quick Start

### 1. Generate Team Packages (`team-coordinator`)
```bash
python3 skills/team-coordinator/scripts/package_team_outputs.py \
  --plan-json path/to/team_plan.json \
  --out-dir ./output/team_packages
```

### 2. Onboard & Ingest Handoff (`researching-assistant`)
```bash
python3 skills/researching-assistant/scripts/workspace_manager.py init-profile \
  --name "Researcher Name" \
  --field "Medicine" \
  --degree "MD/MSc" \
  --experience none \
  --report-email "supervisor@university.edu"

python3 skills/researching-assistant/scripts/workspace_manager.py ingest-handoff \
  --handoff-file path/to/02_For_Researching_Assistant.md
```

---

## License & Commercial Use

This project is released under the **PolyForm Noncommercial License 1.0.0** (`LICENSE`).  
Academic, educational, and non-commercial research use with attribution is permitted. Commercial use, resale, or proprietary hosting requires written permission from the author.

## Citation

If you use this architecture or these skills in your research or teaching, please cite this repository using `CITATION.cff` or the Zenodo DOI once published.
