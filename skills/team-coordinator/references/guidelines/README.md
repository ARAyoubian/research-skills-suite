# Guideline Packs — Item-by-Item Mappings

Each JSON pack maps **every item and lettered subitem** of an official
reporting checklist to the work that satisfies it: project phase, Team
Coordinator task, CRediT role(s), definition of done, verifiable
evidence, applicability condition, common novice error, and the
curriculum module that teaches it
(`researching-assistant/references/curriculum/modules.json`). The
QUADAS-3 pack is an **appraisal** pack (`pack_type: "appraisal"`): it
maps every phase, domain and signaling element of the official tool
the same way, plus the official `judgment_options` and a
`rationale_requirement` per record, because an appraisal judgment
without a recorded justification is not done.

| Pack | Guideline | Items | Subitems | Records | Coverage |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `prisma-2020.json` | PRISMA 2020 | 27 | 21 | 42 | 100% |
| `tripod-ai.json` | TRIPOD+AI (2024) | 27 | 35 | 52 | 100% |
| `strobe.json` | STROBE (combined) | 22 | 18 | 34 | 100% |
| `claim-2024.json` | CLAIM 2024 | 44 | 0 | 44 | 100% |
| `consort-2025.json` | CONSORT 2025 | 30 | 22 | 42 | 100% |
| `quadas-3.json` | QUADAS-3 (appraisal) | 34 records | 0 | 34 | 100% |

Coverage is enforced, not asserted:
`python3 ../scripts/guideline_pack.py validate` fails if any item or
subitem is missing, any field is empty, or any phase / CRediT role /
curriculum-module reference is invalid. It runs in the test suite, so
CI proves coverage on every change.

## How Team Coordinator uses a pack

Set `guideline_id` (`prisma-2020`, `tripod-ai`, `strobe`,
`claim-2024`, `consort-2025`, or `quadas-3`) in the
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

- **CLAIM 2024** — Tejani AS et al. Radiol Artif Intell.
  2024;6(4):e240300. doi:10.1148/ryai.240300. © 2024 RSNA, Inc.; no
  open licence is stated by the publisher, so requirement texts are
  paraphrases only and the official checklist is authoritative.
  Official site: https://pubs.rsna.org/page/ai/claim
- **CONSORT 2025** — Hopewell S et al. BMJ 2025;388:e081123.
  doi:10.1136/bmj-2024-081123. Open access under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  Official site: https://www.consort-spirit.org/
- **QUADAS-3** — Whiting PF et al. Ann Intern Med. 2026;179(4):548-555.
  doi:10.7326/ANNALS-25-02104; tool v1.2 via the University of Bristol.
  No open licence is stated for the tool; paraphrases only, official
  tool and explanation document authoritative. QUADAS-3 supersedes
  QUADAS-2, which is legacy and has no separate pack here.
  Official site: https://www.bristol.ac.uk/population-health-sciences/projects/quadas/quadas-3/

These mappings are an educational/coordination aid. They do not make a
manuscript "guideline-compliant"; only the finished manuscript,
checked against the official checklist, can be that.
