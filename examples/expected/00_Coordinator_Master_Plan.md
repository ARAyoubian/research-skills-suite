# Coordinator Master Plan: PRJ-2026-001

- **Project Title:** AI-Assisted Screening in Systematic Reviews: A Methods Study
- **Study Type:** systematic_review
- **Primary Guideline:** [PRISMA 2020](https://www.prisma-statement.org/prisma-2020)
- **Team Size:** 3
- **Default Report Email:** `supervisor@example.edu`

## Objectives

- Compare dual independent human screening with AI-assisted prioritization
- Measure workload reduction at fixed recall

## CRediT Role Allocation & Team Matrix

| Slot | Researcher | CRediT Roles | Assigned Tasks | Handoff Dependencies |
| :--- | :--- | :--- | :--- | :--- |
| Member_01 | سارا محمدی | Investigation (equal), Data curation (lead) | T-01, T-02 | Screening set feeds Member_02 extraction |
| Member_02 | Reza Karimi | Investigation (equal), Formal analysis (supporting) | T-03 | Depends on Member_01 screening set |
| Member_03 | Maryam Ahmadi | Methodology (lead), Writing - review & editing (equal) | T-04 | Depends on Member_02 extraction |

## Full Project WBS & Deliverables

### Member_01 - سارا محمدی

- **T-01 | Register protocol on OSF** (Phase 1, Deadline: 2027-01-15, Depends On: None) -> DoD: OSF registration DOI recorded in project log
- **T-02 | Dual independent title/abstract screening** (Phase 2, Deadline: 2027-02-15, Depends On: T-01) -> DoD: All records screened blind by two reviewers; conflicts resolved

### Member_02 - Reza Karimi

- **T-03 | Data extraction with dual verification** (Phase 3, Deadline: 2027-03-15, Depends On: T-02) -> DoD: Extraction form completed and verified for every included study

### Member_03 - Maryam Ahmadi

- **T-04 | Synthesis and PRISMA 2020 checklist mapping** (Phase 4, Deadline: 2027-04-15, Depends On: T-03) -> DoD: Every PRISMA 2020 item mapped to a manuscript location

## Guideline Checklist: PRISMA 2020 (18/42 items assigned)

Item-by-item mapping paraphrased from the official checklist: https://www.prisma-statement.org/prisma-2020-checklist — the official text is authoritative. Items marked *unassigned* have no owning task yet; assign them via `guideline_items` on plan tasks or record why they do not apply (see Applicability).

| Item | Section | Mapped Task | Status | Owner | Task | Applicability |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Title | Finalise a descriptive title that explicitly labels the work a systematic review (adding meta-analysis only if one was done) | unassigned | - | - | Always |
| 2 | Abstract | Draft and cross-check the structured abstract against all 12 PRISMA 2020 for Abstracts items | unassigned | - | - | Always |
| 3 | Introduction | Write the rationale: burden/problem, existing evidence, gap or inconsistency, and why a new synthesis is needed now | unassigned | - | - | Always |
| 4 | Introduction | Lock the primary (and any secondary) review question in PICO/PECO or equivalent framework terms | unassigned | - | - | Always |
| 5 | Methods | Operationalise eligibility criteria and pre-specify synthesis groupings (by population, intervention/exposure, comparator, outcome, design, setting as relevant) | assigned | Member_01 | T-01 | Always |
| 6 | Methods | Build the information-source log and execute searches of bibliographic databases plus registers, websites, organisations, and reference lists as planned | assigned | Member_01 | T-02 | Always |
| 7 | Methods | Peer-review, run, and archive the complete line-by-line strategy for each source, translated to its syntax | assigned | Member_01 | T-02 | Always |
| 8 | Methods | Set up dual independent title/abstract and full-text screening with calibration, conflict resolution, and documented automation use | assigned | Member_01 | T-02 | Always |
| 9 | Methods | Pilot a data-collection form and run independent duplicate extraction with adjudication and an author-contact log | assigned | Member_01 | T-02 | Always |
| 10a | Methods | Define the outcome set a priori: domain, measure, metric, time points, and rules for selecting among multiple reported results | assigned | Member_02 | T-03 | Always |
| 10b | Methods | Define all non-outcome variables and coding rules, including handling of missing, unclear, or ambiguous report information | assigned | Member_02 | T-03 | Always |
| 11 | Methods | Choose a design-appropriate risk-of-bias tool, train assessors, and pre-specify independent duplicate assessment | assigned | Member_02 | T-03 | Always |
| 12 | Methods | Pre-specify the effect measure per outcome (e.g. risk ratio, odds ratio, hazard ratio, mean difference, standardised mean difference) with direction of benefit | unassigned | - | - | Always |
| 13a | Methods | Apply the pre-specified grouping rules to assign each included study to its synthesis(es) and document borderline decisions | assigned | Member_03 | T-04 | Always when at least one synthesis is presented; if no synthesis was possible, state why. |
| 13b | Methods | Document and apply reproducible rules for missing SDs/SEs, unit conversions, combining groups, and deriving effect estimates | assigned | Member_03 | T-04 | Applies when any data required preparation, conversion, or imputation; otherwise state none was needed. |
| 13c | Methods | Design the results tables and plots (characteristics, individual effects, forest plots) before populating them | unassigned | - | - | Always |
| 13d | Methods | Pre-specify and run the synthesis: model choice with rationale, heterogeneity estimator/statistics, and named software with version | assigned | Member_03 | T-04 | Applies to any synthesis; meta-analysis details apply when pooling was performed. |
| 13e | Methods | Pre-specify a small number of hypothesis-driven subgroup/meta-regression analyses with direction and credibility safeguards | unassigned | - | - | Applies when heterogeneity was explored; if not explored, state so (and why, if relevant). |
| 13f | Methods | Pre-specify sensitivity analyses (e.g. excluding high risk-of-bias studies, alternative estimators, imputed-data exclusions) | unassigned | - | - | Applies when sensitivity analyses were conducted; if none, state so. |
| 14 | Methods | Plan reporting-bias assessment per synthesis (e.g. funnel-plot asymmetry tests where appropriate, registry/protocol comparison, selection models) | unassigned | - | - | Always to state the method or that assessment was not possible; formal tests apply only when conditions (e.g. enough studies) are met. |
| 15 | Methods | Adopt a certainty framework (e.g. GRADE) and pre-specify rating domains, assessors, and Summary of Findings structure | unassigned | - | - | Always to state the method; if certainty was not assessed, state so explicitly. |
| 16a | Results | Reconcile all screening counts and build the PRISMA 2020 flow diagram from identification to inclusion | assigned | Member_01, Member_03 | T-02, T-04 | Always |
| 16b | Results | Compile the excluded-studies table for full-text exclusions that readers might expect to be included, one primary reason each | unassigned | - | - | Always for studies excluded at full text that might appear to meet criteria; if none, state so. |
| 17 | Results | Build the included-studies characteristics table with a citation for each study/report and pre-specified characteristics | unassigned | - | - | Always |
| 18 | Results | Complete domain-level risk-of-bias assessments for every included study (per outcome where the tool requires) with supporting judgements | assigned | Member_02 | T-03 | Always |
| 19 | Results | Assemble study-level results tables/plots: per-group data, effect estimate, and confidence/credible interval for every outcome | unassigned | - | - | Always |
| 20a | Results | Write a per-synthesis summary of contributing studies' key characteristics and overall risk-of-bias profile | assigned | Member_03 | T-04 | Applies to each synthesis presented; if no synthesis, state why. |
| 20b | Results | Report every pre-specified statistical synthesis with pooled estimate, interval, heterogeneity statistics, and plain-language direction | unassigned | - | - | Applies when statistical synthesis/meta-analysis was performed; otherwise report narrative synthesis results and why pooling was not done. |
| 20c | Results | Report all subgroup/meta-regression results with interaction tests, including null and exploratory findings | unassigned | - | - | Applies when heterogeneity was investigated; if not, state so. |
| 20d | Results | Report every sensitivity analysis result alongside the primary result and judge robustness explicitly | unassigned | - | - | Applies when sensitivity analyses were conducted; if none, state so. |
| 21 | Results | Complete and report per-synthesis reporting-bias assessments, integrating statistical tests with registry/protocol evidence | unassigned | - | - | Applies to each synthesis assessed under item 14; state where assessment was not possible. |
| 22 | Results | Rate certainty per outcome with domain-level footnotes and produce the Summary of Findings table | unassigned | - | - | Applies to each outcome assessed under item 15; if certainty was not assessed, state so. |
| 23a | Discussion | Write the principal-findings interpretation, comparing with prior reviews and relevant external evidence | assigned | Member_03 | T-04 | Always |
| 23b | Discussion | Assess evidence-level limitations: risk of bias, inconsistency, imprecision, indirectness, and missing results across included studies | unassigned | - | - | Always |
| 23c | Discussion | Audit and disclose process limitations: search coverage, language/date limits, screening/extraction errors, automation, and deviations | unassigned | - | - | Always |
| 23d | Discussion | Derive implications separately for practice, policy, and future research, each proportionate to certainty and applicability | unassigned | - | - | Always |
| 24a | Other information | Register the review prospectively (e.g. PROSPERO/OSF) before screening/extraction, or record the decision not to register | assigned | Member_01 | T-01 | Always |
| 24b | Other information | Publish or deposit the dated protocol in an accessible location and link it from the manuscript | assigned | Member_01 | T-01 | Always |
| 24c | Other information | Maintain a dated amendment/deviation log from registration to submission and summarise it in the manuscript | assigned | Member_01 | T-01 | Always to state whether amendments occurred; detail applies when any were made. |
| 25 | Other information | Record all funding and in-kind support at project start and document funder/sponsor roles (or their absence) in design, conduct, and reporting | unassigned | - | - | Always |
| 26 | Other information | Collect competing-interest declarations from every author at project start and refresh them before submission | unassigned | - | - | Always |
| 27 | Other information | Deposit forms, extracted/analysis datasets, and code in a public repository with a DOI and write the availability statement | unassigned | - | - | Always |
