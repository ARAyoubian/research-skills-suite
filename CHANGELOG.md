# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
