# Self-Evolution & Memory Engine Rules

This skill adapts to the researcher over time without ever mutating core
pedagogical rules or the zero-ghostwriting guardrail.

## 1. Memory Operations

Every project report or coaching session triggers deterministic state updates
via `scripts/workspace_manager.py update-state`:

- **INSERT:** New concept gaps, new `tool_gaps`, new completed milestones, or new spaced-review concept cards.
- **UPDATE:** Task status, project progress (computed from completed tasks by default; manual override recorded as `progress_source: manual`), tool proficiency level (`not_started` -> `learning` -> `intermediate` -> `proficient`), and mastery entries.
- **DELETE:** Obsolete blockers or resolved error tags once verified. Tasks removed by a handoff update are marked `removed`, never physically deleted.

## 2. Failure-Gated Reflection & Anchoring

- Log a verbal reflection in `projects/<project_id>/evolution_log.json` only when a researcher hits a recurring conceptual block, tool error, or missed deadline.
- Convert resolved recurring `tool_gaps` into concise troubleshooting anchors inside `researcher_workspace/living_manual.md`.

## 3. Non-Regression Gate

Before appending any new teaching strategy or troubleshooting anchor to
`living_manual.md`, run `scripts/workspace_manager.py regression-gate`. The
gate actually checks, and fails (exit 1) when:

1. `global_profile.json` violates `schemas/global_profile.schema.json`
   (required keys, declared types and enums, email format) or the default
   `report_email` is missing/invalid.
2. A novice researcher is not in `mentorship` mode.
3. Any project's `state.json` is missing, lacks required keys, or carries an
   invalid `report_email`.
4. Any `rolling_summary.md` exceeds the 400-word token budget.
5. The zero-ghostwriting guardrail marker is absent from `living_manual.md`
   or from the skill's `SKILL.md`.

The gate verifies the guardrail's *presence*, not its semantic strength;
human review remains responsible for wording changes.

## 4. Spaced Repetition for Research Concepts (FSRS-inspired)

- Whenever a researcher struggles with a core concept (e.g., confounding,
  PRISMA flow, p-hacking, Git branching), register a concept card in
  `global_fsrs_cards.json` via `fsrs-review`.
- The scheduler is a simple FSRS-inspired heuristic (difficulty/stability
  nudged by rating), **not** the FSRS algorithm and not fitted to review
  history. Do not describe it as FSRS proper.
- During future report check-ins, inject at most 1 brief application check
  for due cards to verify durable retention.
