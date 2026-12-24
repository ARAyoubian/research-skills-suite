# NOETRA Research Skills Suite (`team-coordinator` + `researching-assistant`)

[![License: PolyForm Noncommercial 1.0.0](https://img.shields.io/badge/License-PolyForm_Noncommercial_1.0.0-blue.svg)](./LICENSE)
[![Handoff Spec](https://img.shields.io/badge/Inter--Skill_Contract-Handoff_Spec_v1.1-teal.svg)](./skills/team-coordinator/references/handoff_spec_v1.md)
[![DOI](https://zenodo.org/badge/github/1506850783.svg)](https://doi.org/10.5281/zenodo.25521145)
[![CI](https://github.com/ARAyoubian/research-skills-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/ARAyoubian/research-skills-suite/actions/workflows/ci.yml)

> **Zero-Ghostwriting AI Research Coordination & Mentoring Architecture**
> مجموعه اسکیل‌های هماهنگ مدیریت تیم پژوهش و منتورینگ علمی (بدون شبح‌نویسی)

Zero-ghostwriting is this architecture's **educational policy**: the
researcher authors and executes 100% of the work while the skills mentor,
coordinate and track. It is deliberately stricter than ICMJE/COPE require
(those demand human accountability and AI-use disclosure, not a total ban on
AI drafting).

## Overview | معرفی

This repository contains two complementary AI agent skills with
deterministic state scripts, designed for academic research teams, principal
investigators (PIs), and student researchers:

1. **`team-coordinator` (`skills/team-coordinator/`)**
   Turns a research title, objectives, and team roster into a
   guideline-aligned Work Breakdown Structure (EQUATOR playbooks: **PRISMA
   2020**, **STROBE**, **CONSORT/SPIRIT**, **TRIPOD+AI 2024**, **CLAIM**,
   **COREQ/SRQR**, **OSF/FAIR**), allocates **CRediT** contributor roles
   across 1 to N members, validates the plan (task fields, duplicate
   slots/task IDs, dependency cycles, emails/URLs), and deterministically
   packages:
   - `00_Coordinator_Master_Plan.md`
   - Individual per-researcher ZIP archives containing `01_Researcher_Action_Guide.md` and `02_For_Researching_Assistant.md` (**Handoff Spec v1.1**, including optional per-project `report_email`).
   - **Item-by-item guideline packs** for PRISMA 2020 (27 items, 21
     subitems), TRIPOD+AI (27 items, 35 subitems), STROBE (22 items,
     18 subitems), CLAIM 2024 (44 items) and CONSORT 2025 (30 items,
     22 subitems), plus a **QUADAS-3 appraisal pack** (34 records:
     phases, domains, signaling elements, judgment options and
     rationale requirements; QUADAS-2 is superseded/legacy): every
     checklist item/subitem mapped to a task, CRediT role(s),
     definition of done, evidence, applicability and curriculum
     module, with 100% coverage validated in CI. Set `guideline_id` in
     the plan and claim items via `guideline_items`; the master plan
     renders a per-project checklist with per-item assignment status.
     See `skills/team-coordinator/references/guidelines/README.md`.

2. **`researching-assistant` (`skills/researching-assistant/`)**
   A zero-ghostwriting research mentor and tool coach that ingests
   `02_For_Researching_Assistant.md` (spec v1.1; v1.0 also accepted) into
   isolated parallel project folders, enforces 3-tier lazy context loading,
   teaches methodology via Socratic scaffolding, coaches 50 research tools
   (100 curated tutorials), schedules FSRS-inspired spaced-repetition
   concept reviews, and builds bilingual (Persian + English) 72-hour
   progress digests.
   - **Curriculum modules** (`references/curriculum/modules.json`, English
     core with a Persian overlay in `modules.fa.json`) are linked from
     guideline-pack items, so the researcher meets each module — objective,
     exercise with concrete output, pass criterion, official sources —
     exactly when their task needs it.
   - **Verified tool catalog:** every tool carries its official URL,
     cost/license note, free alternative, and `last_verified` date
     (verified 2026-12-24). Re-verify periodically with
     `scripts/check_tool_links.py --live`; verification older than 90 days
     is reported as stale, never silently presented as fresh.
   - Digests are **consent-gated**: they are built only after the researcher
     explicitly consents, and can be paused, resumed, or withdrawn at any
     time. Building a digest never advances any cursor; cursors advance per
     recipient only via `confirm-digest-sent` after successful delivery.
   - During onboarding, the researcher supplies their **default supervisor
     `report_email`** (no hardcoded emails). For **parallel projects**, each
     project can specify its own `report_email` (via Handoff frontmatter,
     `--report-email` during `ingest-handoff`, or `update-state`); digests
     are grouped by recipient.
   - Re-ingesting an existing project never overwrites state silently:
     `--update-existing` merges while preserving progress, `--force-reset`
     backs up first.

## Architecture & Inter-Skill Workflow

```text
[Principal Investigator / Team Lead]
        │
        ▼
  team-coordinator
  ├── Selects EQUATOR / FAIR Playbook
  ├── Allocates CRediT Roles (1..N Members)
  └── Runs package_team_outputs.py (validates plan, aggregates errors)
        │
        ├──► 00_Coordinator_Master_Plan.md
        └──► Member0X_<Name>.zip
                ├── 01_Researcher_Action_Guide.md
                └── 02_For_Researching_Assistant.md (Handoff Spec v1.1 + optional report_email)
                        │
                        ▼
              researching-assistant
              ├── workspace_manager.py init-profile (default report_email + digest consent)
              ├── workspace_manager.py ingest-handoff (v1.1/v1.0; no silent overwrite)
              ├── Isolated projects/<project_id>/ state, task metadata & digest cursor
              ├── Socratic Curriculum + 50-Tool Lookup
              ├── FSRS-inspired Concept Review + Regression Gate
              └── 72h Bilingual Digests (consent-gated; confirm after delivery)
```

## Repository Structure

```text
.
├── CITATION.cff
├── CHANGELOG.md
├── LICENSE
├── README.md
├── ROADMAP.md
├── examples/                  # runnable sample plan + expected outputs
├── tests/                     # stdlib unittest suite (no extra dependencies)
├── .github/workflows/ci.yml   # tests + Quick Start smoke test
└── skills/
    ├── team-coordinator/
    │   ├── SKILL.md
    │   ├── references/
    │   │   ├── credit_role_matrix.md
    │   │   ├── guidelines/          # item/appraisal packs (6 guidelines)
    │   │   ├── guidelines_playbooks.md
    │   │   └── handoff_spec_v1.md   # documents Handoff Spec v1.1
    │   └── scripts/
    │       ├── guideline_pack.py
    │       └── package_team_outputs.py
    └── researching-assistant/
        ├── SKILL.md
        ├── references/
        │   ├── curriculum/ (01..05 + modules.json + modules.fa.json)
        │   ├── tools/tools_catalog.json
        │   ├── email_templates.md
        │   └── evolution_engine.md
        ├── schemas/
        │   └── global_profile.schema.json
        └── scripts/
            ├── check_tool_links.py
            └── workspace_manager.py
```

## Installation

The skills follow the `SKILL.md` agent-skill format and are
capability-based, not tied to one platform:

- **Muse / Muse and other SKILL.md-compatible agents:** copy (or
  symlink) `skills/team-coordinator/` and `skills/researching-assistant/`
  into your agent's skills directory. Each skill's "Platform Mapping"
  section lists the host capabilities it needs (file presentation;
  researching-assistant additionally needs a recurring schedule and email
  sending for digests, used only with recorded consent).
- **Scripts only:** both scripts run standalone with Python 3.11+,
  standard library only — no installation step.

## Quick Start

These exact commands are exercised in CI against `examples/team_plan.json`.

### 1. Generate Team Packages (`team-coordinator`)

```bash
python3 skills/team-coordinator/scripts/package_team_outputs.py \
  --plan-json examples/team_plan.json \
  --out-dir ./output/team_packages
```

### 2. Onboard & Ingest a Project (`researching-assistant`)

```bash
python3 skills/researching-assistant/scripts/workspace_manager.py \
  --workspace ./output/researcher_workspace init-profile \
  --name "Sara Mohammadi" \
  --field "Medicine" \
  --degree "MD student" \
  --experience none \
  --report-email "supervisor@example.edu" \
  --digest-consent granted

python3 skills/researching-assistant/scripts/workspace_manager.py \
  --workspace ./output/researcher_workspace ingest-handoff \
  --handoff-file examples/expected/02_For_Researching_Assistant.example.md
```

`--digest-consent granted` records the researcher's explicit consent for
automatic supervisor digests; omit it (default `not-granted`) and no digest
will ever be built until consent is given via `set-digest-consent`.

### 3. Build, Send, Confirm a Digest

```bash
# Build only — advances no cursor. Returns a digest_id and one entry per recipient.
python3 skills/researching-assistant/scripts/workspace_manager.py \
  --workspace ./output/researcher_workspace build-3day-digest

# After each recipient's email is actually delivered, confirm that recipient:
python3 skills/researching-assistant/scripts/workspace_manager.py \
  --workspace ./output/researcher_workspace confirm-digest-sent \
  --digest-id <digest_id> --recipient supervisor@example.edu
```

### 4. Verify Workspace Integrity

```bash
python3 skills/researching-assistant/scripts/workspace_manager.py \
  --workspace ./output/researcher_workspace regression-gate
```

Upgrading a v1.0.0 workspace: run `workspace_manager.py migrate` once. It
backs up the profile, adds a not-granted consent record (digests stay off
until the researcher opts in), and restores task metadata arrays.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Standard library only; CI runs the suite on Python 3.11 and 3.12 plus the
Quick Start smoke test above.

## Limitations & Maturity

This is a **research prototype** (v1.1.0 released; scientific-depth work
unreleased on top), intended to run under human mentor supervision — not
an autonomous research manager.

- PRISMA 2020, TRIPOD+AI, STROBE, CLAIM 2024 and CONSORT 2025 are
  mapped item-by-item, and QUADAS-3 as an appraisal pack (100%
  coverage, validated in CI); requirement texts are paraphrases and
  the official checklists/tool remain authoritative. Other playbooks
  (SPIRIT, COREQ/SRQR) align WBS phases only. The accurate
  claims are "guideline-mapped" / "guideline-aligned", not
  "guideline-compliant" — only a finished manuscript can be that.
- Concept review uses a simple **FSRS-inspired heuristic**, not the FSRS
  algorithm, and is not fitted to review history.
- Curriculum modules are concise, exercise-based pointers to authoritative
  sources, not substitutes for them.
- Tool catalog cost/license data was verified on 2026-12-24 and goes
  stale; `check_tool_links.py` reports freshness and link health, but
  prices and licensing change without notice.
- The regression gate checks the zero-ghostwriting guardrail's presence and
  state/schema integrity; it cannot judge semantic weakening of the policy.
- Digest delivery depends on the host agent's email capability; the state
  engine only builds digests and records confirmed delivery.

## License & Commercial Use

This project is released under the **PolyForm Noncommercial License 1.0.0**
(`LICENSE`, verbatim text with Required Notice). Note that this is a
source-available noncommercial license, **not** an OSI-approved open source
license. Academic, educational, and other noncommercial use is permitted
under its terms. Commercial use, resale, or proprietary hosting requires a
separate written commercial license from the author
(**Amirreza Ayoubian / NOETRA**, via https://github.com/ARAyoubian).

## Citation

If you use this architecture or these skills in your research or teaching,
please cite this repository using `CITATION.cff`.

- **Concept DOI** (always resolves to the latest version):
  https://doi.org/10.5281/zenodo.25521145
- **Version DOI:** each tagged GitHub release is archived by Zenodo with its
  own version DOI; cite the version DOI of the exact release you used
  (listed on the Zenodo record) for reproducibility.
