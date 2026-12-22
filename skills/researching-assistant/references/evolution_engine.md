# Self-Evolution & Memory Engine Rules

This skill adapts to the researcher over time without ever mutating core pedagogical rules or zero-ghostwriting guardrails.

## 1. Memory Operations (MemSkill)

Every project report or coaching session triggers deterministic state updates via `scripts/workspace_manager.py update-state`:

- **INSERT:** New concept gaps, new `tool_gaps`, new completed milestones, or new FSRS concept cards.
- **UPDATE:** Task status, project progress score (`retro_progress_score` in `[0.0, 1.0]`), tool proficiency level (`not_started` -> `learning` -> `intermediate` -> `proficient`), and mastery vector entries.
- **DELETE:** Obsolete blockers or resolved error tags once verified.

## 2. Failure-Gated Reflection & Anchoring (Reflexion + SkillRevise)

- Log a verbal reflection in `projects/<project_id>/evolution_log.json` only when a researcher hits a recurring conceptual block, tool error, or missed deadline.
- Convert resolved recurring `tool_gaps` into concise troubleshooting anchors inside `researcher_workspace/living_manual.md`.

## 3. Non-Regression Gate (Skill-V)

- Before appending any new teaching strategy or troubleshooting anchor to `living_manual.md`, run `scripts/workspace_manager.py regression-gate` to confirm:
  1. No zero-ghostwriting rule is weakened.
  2. JSON schemas for `global_profile.json` and `projects/<id>/state.json` remain valid.
  3. Rolling summary stays under the 400-word token budget.

## 4. Spaced Repetition for Research Concepts (FSRS)

- Whenever a researcher struggles with a core concept (e.g., confounding, PRISMA flow, p-hacking, Git branching), register a concept card in `global_fsrs_cards.json` via `fsrs-review`.
- During future report check-ins, inject at most 1 brief application check for due cards to verify durable retention.
