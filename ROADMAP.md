# Roadmap

NOETRA Research Skills Suite has one core: two skills
(`team-coordinator`, `researching-assistant`) and the Handoff Spec
contract between them. Development strengthens that core — scientific
accuracy, daily usability for a real mentorship programme, and a public
product a researcher can install without help. Anything that does not
serve the core is out of scope.

## Shipped

- **v1.0.0** — Initial release: Team Coordinator + Researching Assistant,
  Handoff Spec v1.0, 50-tool catalog.
- **v1.1.0** (2026-12-24) — Hardening: no silent state overwrite,
  consent-gated digests with confirm-after-delivery, complete Handoff
  Spec v1.1 (v1.0 still readable), aggregated plan validation, tests
  and CI, honest claims (FSRS-inspired, guideline-aligned).

- **v1.2.0** (2026-12-24) — Scientific depth: item-by-item guideline
  packs (PRISMA 2020, TRIPOD+AI, STROBE, CLAIM 2024, CONSORT 2025,
  QUADAS-3 appraisal), curriculum modules with a Persian overlay, and
  a verified 50-tool catalog.

## Shipped in v1.2.0: scientific depth

The core becomes scientifically deep before it becomes broader:

1. **Item-by-item guideline mapping** — every item and subitem of
   PRISMA 2020, TRIPOD+AI, STROBE, CLAIM 2024 and CONSORT 2025, plus
   QUADAS-3 as an appraisal pack (QUADAS-2 superseded/legacy), mapped
   to a WBS task, CRediT
   role(s), definition of done, delivery evidence, applicability
   condition, common novice error, and curriculum module, with a
   coverage validator proving 100% item coverage in CI. Team
   Coordinator renders a per-project guideline checklist with
   per-item assignment status.
2. **Real curriculum** — modules linked to guideline items/tasks, each
   with objective, prerequisite, explanation, exercise with concrete
   output, common error, pass criterion, and official sources. English
   core with a Persian language pack overlay, so the mentorship
   programme and the public product share one curriculum.
3. **Verified tool catalog** — all 50 tools with official link,
   cost/license note, free alternative, and a `last_verified` date;
   a link-check script for periodic re-verification, with stale
   verification reported visibly rather than silently claimed fresh.

## Later, by real need

- **Field fixes first:** friction observed in real team use outranks
  new features.
- **More guideline packs** (SPIRIT, COREQ/SRQR, STARD, …) only when a
  real project needs them, built the same item-by-item way.
- **Onboarding and wider deployment in 2027**, once the scientific
  core is complete and stable.

## Explicitly cut

- A full FSRS algorithm (FSRS-inspired scheduling is sufficient here).
- Notion/ecosystem bridges and platform integrations in the core.
- A public benchmark suite.
- Designing around article instrumentation; efficiency for real teams
  is the metric.

## Working rules

- **Claim = implementation + test.** Documentation never runs ahead
  of the code.
- **Backward compatibility:** Handoff v1.0/v1.1 files and existing
  workspaces keep working; migrations back up first.
- **Minimal data:** only what mentoring or a pre-defined metric needs,
  with consent and a deletion path.
- **Small core, optional edges:** integrations, if they ever come,
  stay outside the two skills.
