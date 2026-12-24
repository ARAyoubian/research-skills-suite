# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

Scientific-depth release in preparation: the core becomes scientifically
deep before it becomes broader (see `ROADMAP.md`).

### Added

- Item-by-item guideline packs for **PRISMA 2020** (27 items, 21
  subitems, 42 records), **TRIPOD+AI** (27 items, 35 subitems, 52
  records), **STROBE** (22 items, 18 subitems, 34 records),
  **CLAIM 2024** (44 items, 44 records) and **CONSORT 2025** (30
  items, 22 subitems, 42 records), plus a **QUADAS-3 appraisal pack**
  (34 records covering its 6 phases, 4 risk-of-bias domains, 20
  signaling questions, applicability and overall judgments, each with
  official judgment options and a rationale requirement; QUADAS-2 is
  superseded/legacy and has no separate pack): every
  checklist item/subitem mapped to phase, task, CRediT role(s),
  definition of done, evidence, applicability, common novice error and
  curriculum module. Requirement texts are paraphrases; official
  checklists are linked and authoritative (attribution in
  `skills/team-coordinator/references/guidelines/README.md`).
- `guideline_pack.py` coverage validator (100% item/subitem coverage,
  unique IDs, complete fields, valid references) wired into the test
  suite; `checklist` command renders per-project item status.
- Team plans may set `guideline_id` and claim items per task via
  `guideline_items`; the master plan then includes the per-project
  guideline checklist. Plans without `guideline_id` are unchanged, and
  Handoff Spec v1.0/v1.1 reading is unaffected.
- Randomised-trial-conduct curriculum module (English core + Persian
  overlay), linked from CONSORT 2025 items.
- Curriculum modules (`modules.json`, English core) linked from
  guideline items, each with objective, prerequisite, explanation,
  exercise with concrete output, common error, pass criterion and
  official sources; Persian overlay (`modules.fa.json`) for title,
  objective and explanation.
- Tool catalog verification: official URL, corrected cost tier,
  cost/license note, free alternative and `last_verified` (2026-12-24)
  for all 50 tools; `check_tool_links.py` for offline structure/
  freshness checks and live link checking; `lookup-tool` surfaces the
  verification fields.
- `ROADMAP.md`: core-only development direction.

## [1.1.0] - 2026-12-24

Hardening release: data safety, contract completeness, and claims that match
the implementation. No new research features.

### Added

- Explicit, recorded researcher consent for automatic 72-hour supervisor
  digests (`digest_consent`), with `set-digest-consent`, `pause-digests`, and
  `resume-digests`. Digests are never built without consent.
- `confirm-digest-sent` command: digest cursors advance per recipient only
  after successful delivery, idempotently.
- `ingest-handoff --update-existing` (merge preserving progress; removed
  tasks marked `removed`) and `--force-reset` (timestamped backup first).
- `migrate` command for v1.0.0 workspaces (profile backup, consent record,
  task metadata restore; idempotent).
- Handoff Spec **v1.1**; the reader accepts both v1.0 and v1.1.
- `examples/` with a complete sample plan and expected outputs; `tests/`
  (stdlib `unittest`, 26 tests); GitHub Actions CI (Python 3.11/3.12 plus a
  Quick Start smoke test).
- README Installation, Limitations & Maturity, and Concept vs Version DOI
  sections.

### Changed

- `build-3day-digest` no longer advances cursors; `--mark-sent` is deprecated
  and ignored with a warning.
- Ingest validates every required Handoff key, `spec_version`, and
  `total_tasks` against parsed tasks; task phase/dependencies/DoD/tools/
  deadline are preserved into state, rolling summary, and digests.
- `package_team_outputs.py` validates the whole plan and reports all errors
  at once (task fields, duplicate slots/task IDs, dependency cycles/unknown
  references, email/URL formats, list types); unknown CRediT roles warn.
- Persian names/titles are preserved in slugs and researcher IDs; YAML
  frontmatter is JSON-quoted and Markdown table cells are escaped, so
  quotes, colons, pipes, and duplicate names are safe.
- Progress is computed from completed tasks by default; manual `--progress`
  is recorded as `progress_source: manual`. Project completion is
  idempotent; unknown task IDs and malformed `--tool-level` are clean
  errors instead of tracebacks.
- `regression-gate` now validates the profile against
  `global_profile.schema.json`, every project state, the 400-word summary
  budget, and the presence of the zero-ghostwriting guardrail.
- Skills rewritten capability-based and platform-neutral, with a Platform
  Mapping section each; no platform-specific tool names or paths.
- Claims aligned with implementation: "FSRS-inspired" (not FSRS),
  "guideline-aligned" (not "guideline-compliant"), and zero-ghostwriting
  framed as this architecture's educational policy rather than an
  ICMJE/COPE requirement. SPIRIT links fixed to point at the current
  statement via EQUATOR.
- `LICENSE` replaced with the verbatim PolyForm Noncommercial 1.0.0 text
  plus Required Notice; README states explicitly that this is not an
  OSI-approved open source license.

### Fixed

- Re-ingesting a project silently destroyed researcher state.
- A failed digest email permanently dropped its logs from later digests.
- Task deadlines/DoD/dependencies were dropped between handoff and digest.

## [1.0.0] - 2026-12-22

### Added

- Initial release: `team-coordinator` (EQUATOR playbooks, CRediT allocation,
  per-researcher ZIP packages, Handoff Spec v1.0) and
  `researching-assistant` (zero-ghostwriting mentoring, 50-tool catalog,
  spaced concept review, bilingual 72-hour digests routed per project).
- `CITATION.cff` with Zenodo Concept DOI 10.5281/zenodo.25521145.
- PolyForm Noncommercial licensing.
