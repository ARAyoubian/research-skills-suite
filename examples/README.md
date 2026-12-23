# Examples

`team_plan.json` is a complete, valid input for `team-coordinator`: a
systematic-review project with three members (one with a Persian name, one
with a per-member `report_email` override).

Run it exactly as in the README Quick Start:

```bash
python3 skills/team-coordinator/scripts/package_team_outputs.py \
  --plan-json examples/team_plan.json \
  --out-dir ./output/team_packages
```

`expected/` contains the deterministic outputs of that command for
reference and regression testing:

- `00_Coordinator_Master_Plan.md` — the full team plan.
- `02_For_Researching_Assistant.example.md` — Member_01's Handoff Spec v1.1
  file, extracted from her ZIP. It can be ingested directly:

```bash
python3 skills/researching-assistant/scripts/workspace_manager.py \
  --workspace ./output/researcher_workspace ingest-handoff \
  --handoff-file examples/expected/02_For_Researching_Assistant.example.md
```
