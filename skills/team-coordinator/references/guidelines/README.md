# Guideline Packs — Item-by-Item Mappings

Each JSON pack maps **every item and lettered subitem** of an official
reporting checklist to the work that satisfies it: project phase, Team
Coordinator task, CRediT role(s), definition of done, verifiable
evidence, applicability condition, common novice error, and the
curriculum module that teaches it
(`researching-assistant/references/curriculum/modules.json`).

| Pack | Guideline | Items | Subitems | Records | Coverage |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `prisma-2020.json` | PRISMA 2020 | 27 | 21 | 42 | 100% |
| `tripod-ai.json` | TRIPOD+AI (2024) | 27 | 35 | 52 | 100% |
| `strobe.json` | STROBE (combined) | 22 | 18 | 34 | 100% |

Coverage is enforced, not asserted:
`python3 ../scripts/guideline_pack.py validate` fails if any item or
subitem is missing, any field is empty, or any phase / CRediT role /
curriculum-module reference is invalid. It runs in the test suite, so
CI proves coverage on every change.

## How Team Coordinator uses a pack

Set `guideline_id` (`prisma-2020`, `tripod-ai`, or `strobe`) in the
team plan JSON and list owned items on tasks via `guideline_items`
(e.g. `["PRISMA-8", "PRISMA-9"]`). Packaging validates every reference
and appends a per-project checklist to `00_Coordinator_Master_Plan.md`
showing each item as `assigned` (owner + task) or `unassigned`, with
its applicability condition. Plans without `guideline_id` behave
exactly as before.

## Sources, licensing, attribution

Requirement texts are faithful **paraphrases** written for this
project; the official checklists remain authoritative and are linked
from each pack (`checklist_url`).

- **PRISMA 2020** — Page MJ et al. BMJ 2021;372:n71.
  doi:10.1136/bmj.n71. Checklists distributed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/);
  official site: https://www.prisma-statement.org/prisma-2020-checklist
- **TRIPOD+AI** — Collins GS et al. BMJ 2024;385:e078378.
  doi:10.1136/bmj-2023-078378. Open access under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/);
  official site: https://www.tripod-statement.org/
- **STROBE** — von Elm E et al. PLoS Med 2007;4(10):e296.
  doi:10.1371/journal.pmed.0040296. PLoS Medicine version open access
  under a Creative Commons Attribution licence (version unspecified in
  the 2007 notice); cite the guideline however it is used.
  Official site: https://www.strobe-statement.org/checklists/

These mappings are an educational/coordination aid. They do not make a
manuscript "guideline-compliant"; only the finished manuscript,
checked against the official checklist, can be that.
