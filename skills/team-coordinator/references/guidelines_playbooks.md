# Authoritative Study Design Playbooks & WBS Guidelines

Use these cached playbooks to structure any research project from zero to submission. If the project falls outside these study types, query the fallback authoritative portals listed at the bottom.

PRISMA 2020, TRIPOD+AI, STROBE, CLAIM 2024 and CONSORT 2025 have
item-by-item packs in `guidelines/`, and QUADAS-3 has an appraisal pack
(see `guidelines/README.md`): build those WBSs from the pack, set
`guideline_id` in the plan, and claim items via `guideline_items` so
the master plan renders the per-project checklist. QUADAS-3 supersedes
QUADAS-2 (legacy; no separate pack).

## 1. Systematic Review & Meta-Analysis
- **Standards:** [PRISMA 2020](https://www.prisma-statement.org/prisma-2020), [PRISMA 2020 Checklist](https://www.prisma-statement.org/prisma-2020-checklist), [Cochrane Handbook](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current).
- **Standard WBS Phases:**
  1. Question framing (PICO/PEO + FINER) & Protocol registration (PROSPERO / [OSF](https://help.osf.io/article/330-welcome-to-registrations)).
  2. Multi-database search strategy & deduplication (Zotero / EndNote).
  3. Dual independent Title/Abstract & Full-Text screening + conflict resolution (Rayyan / Covidence / ASReview).
  4. Data extraction & Risk of Bias assessment (dual verification; for diagnostic-accuracy reviews use the QUADAS-3 appraisal pack, `guideline_id: quadas-3`, judged per estimate with recorded rationale — QUADAS-2 is superseded/legacy).
  5. Quantitative synthesis / Meta-analysis (RevMan / R `metafor`) or narrative synthesis.
  6. IMRaD manuscript + PRISMA flow diagram + Cover letter & submission.

## 2. Observational Study (Cohort, Case-Control, Cross-Sectional)
- **Standards:** [STROBE Statement](https://equator-network.org/reporting-guidelines/strobe/).
- **Standard WBS Phases:**
  1. Research question, variables/confounders definition, sample size calculation (G*Power).
  2. Protocol & Ethics/IRB approval (hard dependency before data collection).
  3. Data capture instrument setup (REDCap / Qualtrics / LimeSurvey) & data collection.
  4. Data cleaning, missingness audit, descriptive & multivariable regression analysis (R / Python / Jamovi / SPSS).
  5. STROBE checklist mapping, IMRaD manuscript drafting & submission.

## 3. Randomized Controlled Trial / Experimental Intervention
- **Standards:** [SPIRIT statement via EQUATOR](https://equator-network.org/reporting-guidelines/) (use the current SPIRIT update listed there), [CONSORT 2025](https://www.consort-spirit.org/) (item pack: `guidelines/consort-2025.json`, `guideline_id: consort-2025`).
- **Standard WBS Phases:**
  1. Protocol design (per current SPIRIT checklist), power calculation, randomization/blinding plan.
  2. Ethics/IRB approval & public trial registration (hard gate before enrollment).
  3. Enrollment & intervention execution (REDCap / OpenClinica) with milestone gates (25%, 50%, 75%, 100%).
  4. Pre-specified intention-to-treat analysis & CONSORT flow diagram.
  5. Manuscript preparation, data sharing plan & submission.

## 4. Machine Learning, Prediction Modeling & Data-Driven Research
- **Standards:** [TRIPOD+AI 2024](https://equator-network.org/reporting-guidelines/tripod-statement/), [CLAIM 2024](https://pubs.rsna.org/page/ai/claim) (medical imaging; item pack: `guidelines/claim-2024.json`, `guideline_id: claim-2024`), [FAIR Principles](https://www.gofair.foundation/fair-principles), [The Turing Way](https://book.the-turing-way.org/reproducible-research/vcs/).
- **Standard WBS Phases:**
  1. Problem framing, dataset governance/IRB check, OSF preregistration & Git repo setup.
  2. Exploratory data analysis, leakage-free train/val/test split, data dictionary & missingness audit.
  3. Baseline model training, hyperparameter tuning, calibration & external/internal validation.
  4. Error analysis, subgroup fairness/bias audit, interpretability & reproducible figures (Python / R / Quarto).
  5. TRIPOD+AI checklist mapping, code/model card release & IMRaD submission.

## 5. Qualitative & Mixed-Methods Research
- **Standards:** COREQ / SRQR via [EQUATOR Network](https://equator-network.org/reporting-guidelines/).
- **Standard WBS Phases:**
  1. Research paradigm & interview/focus-group guide design + IRB approval.
  2. Purposive sampling, data collection & verbatim transcription.
  3. Dual coding, theme saturation & codebook audit (MAXQDA / NVivo / ATLAS.ti / Taguette).
  4. Triangulation / member checking & COREQ/SRQR reporting.

## 6. Authoritative External Fallbacks (When Study Type Is Outside Cached Playbooks)
- **700+ Reporting Guidelines (ARRIVE, CHEERS, SQUIRE, CARE, STARD, etc.):** [EQUATOR Network Library](https://equator-network.org/reporting-guidelines/)
- **Academic Project WBS & Dependencies:** [NIH/UNMC Research Project Management WBS](https://www.unmc.edu/gradstudies/_documents/salm_241121_using_project_management_in_your_ms__phd_slides.pdf) and [CASRAI Research Project Management Guide](https://casrai.org/guides/research-project-management-for-principal-investigators)
- **Ethics & Authorship Governance:** [COPE Code of Conduct](https://publicationethics.org/about/what-we-do/our-story/history-code-conduct) and [ICMJE Recommendations](https://www.icmje.org/recommendations/)
