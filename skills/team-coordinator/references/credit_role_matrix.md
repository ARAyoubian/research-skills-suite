# Team Role Allocation Standards (CRediT + NIH Team Science)

Allocate responsibilities transparently using the [ANSI/NISO Z39.104-2022 CRediT Taxonomy](https://credit.niso.org/contributor-roles/) and [NIH Collaboration and Team Science Field Guide](https://www.cancer.gov/about-nci/organization/crs/research-initiatives/team-science-field-guide/collaboration-team-science-guide.pdf).

## The 14 CRediT Contributor Roles

Assign each role with a contribution degree (`lead`, `equal`, or `supporting`):

1. **Conceptualization** (formulating research goals and aims)
2. **Data curation** (cleaning, maintaining, and documenting research data)
3. **Formal analysis** (statistical, mathematical, or computational analysis)
4. **Funding acquisition** (securing financial support)
5. **Investigation** (conducting experiments, screening, or data collection)
6. **Methodology** (designing study methodology and models)
7. **Project administration** (coordinating timelines, deliverables, and dependencies)
8. **Resources** (providing study materials, datasets, or computing tools)
9. **Software** (programming, algorithm implementation, and code testing)
10. **Supervision** (oversight and mentorship responsibility)
11. **Validation** (verifying reproducibility of results and experiments)
12. **Visualization** (preparing figures, tables, and graphical abstracts)
13. **Writing - original draft** (creating the initial manuscript draft)
14. **Writing - review & editing** (critical review, commentary, and revision)

## Team Sizing & Dependency Rules

- **1 Researcher (Solo):** Assign all applicable roles as `lead`; sequence tasks strictly linearly to avoid overload.
- **2 Researchers:** Split Investigation/Screening equally (mandatory dual independent screening for systematic reviews); pair Methodology/Data Curation with Formal Analysis/Software so both cross-validate each other.
- **3 to 5 Researchers:** Assign distinct primary owners per phase while keeping dual verification on high-risk gates (literature screening, data extraction, statistical code validation, and manuscript critical review).
- **6+ Researchers:** Group into sub-teams (Literature/Protocol, Data/Investigation, Analysis/Software, Writing/Submission) with explicit `depends_on` handoff links between sub-teams.
- **Hard Dependency Rule:** Ethics/IRB approval and protocol preregistration MUST precede data collection; Data Dictionary and cleaned dataset MUST precede final modeling/analysis.
