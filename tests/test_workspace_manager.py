"""Tests for skills/researching-assistant/scripts/workspace_manager.py.

Covers WP-01 (re-ingest safety), WP-02 (digest confirm cycle), WP-03
(consent/pause), WP-05 (Handoff v1.1 + v1.0 backward compatibility),
WP-07 (state operation correctness), WP-08 (regression gate) and the
section-5 release test matrix of the v1.1 plan.
"""
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WM = ROOT / "skills/researching-assistant/scripts/workspace_manager.py"
PKG = ROOT / "skills/team-coordinator/scripts/package_team_outputs.py"
EXAMPLE_PLAN = ROOT / "examples/team_plan.json"

HANDOFF_V10 = """---
spec_version: "1.0"
project_id: "PRJ-OLD-001"
project_title: "Legacy Project"
study_type: "observational"
primary_guideline: "STROBE"
guideline_url: "https://equator-network.org/reporting-guidelines/strobe/"
assigned_researcher_slot: "Member_01"
credit_roles: ["Investigation (lead)"]
recommended_tools: ["Zotero"]
total_tasks: 1
---

# Project Brief (Compact Context for Assistant)

- **Objective:** Legacy objective
- **Role Scope:** Everything
- **Handoff Dependencies:** None

# Assigned Tasks

## T-01 | Legacy task

- **Phase:** 1
- **Depends On:** None
- **DoD:** Done when checked
- **Suggested Tools:** Zotero
- **Deadline:** 2027-01-01
"""


class WorkspaceCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name) / "researcher_workspace"

    def tearDown(self):
        self.tmp.cleanup()

    def wm(self, *args, expect=0):
        proc = subprocess.run(
            [sys.executable, str(WM), "--workspace", str(self.ws), *args],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, expect,
                         f"{args}\nstdout={proc.stdout}\nstderr={proc.stderr}")
        return proc

    def wm_json(self, *args, expect=0):
        return json.loads(self.wm(*args, expect=expect).stdout)

    def init(self, consent="granted", name="سارا محمدی"):
        return self.wm_json(
            "init-profile", "--name", name, "--field", "Medicine",
            "--degree", "MD student", "--experience", "none",
            "--report-email", "supervisor@example.edu",
            "--digest-consent", consent)

    def make_handoffs(self):
        out = Path(self.tmp.name) / "packages"
        proc = subprocess.run(
            [sys.executable, str(PKG), "--plan-json", str(EXAMPLE_PLAN),
             "--out-dir", str(out)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        handoffs = []
        for z in sorted(out.glob("*.zip")):
            dest = Path(self.tmp.name) / (z.stem + "_handoff.md")
            with zipfile.ZipFile(z) as zf:
                dest.write_bytes(zf.read("02_For_Researching_Assistant.md"))
            handoffs.append(dest)
        return handoffs

    def state(self, project_id="PRJ-2026-001"):
        slug = project_id.replace("-", "-")
        return json.loads((self.ws / "projects" / slug / "state.json")
                          .read_text(encoding="utf-8"))


class TestIngestSafety(WorkspaceCase):
    def test_reingest_without_flag_refuses_and_preserves_state(self):
        self.init()
        handoff = self.make_handoffs()[0]
        self.wm_json("ingest-handoff", "--handoff-file", str(handoff))
        self.wm_json("update-state", "--project-id", "PRJ-2026-001",
                     "--complete-task", "T-01", "--note", "done")
        before = self.state()
        proc = self.wm("ingest-handoff", "--handoff-file", str(handoff), expect=1)
        self.assertIn("already exists", proc.stderr)
        self.assertEqual(self.state(), before)

    def test_update_existing_preserves_progress(self):
        self.init()
        handoff = self.make_handoffs()[0]
        self.wm_json("ingest-handoff", "--handoff-file", str(handoff))
        self.wm_json("update-state", "--project-id", "PRJ-2026-001",
                     "--complete-task", "T-01")
        payload = self.wm_json("ingest-handoff", "--handoff-file", str(handoff),
                               "--update-existing")
        self.assertEqual(payload["mode"], "updated")
        st = self.state()
        self.assertEqual(st["completed_tasks"], ["T-01"])
        self.assertEqual(st["retro_progress_score"], 0.5)
        t1 = next(t for t in st["tasks"] if t["task_id"] == "T-01")
        self.assertEqual(t1["status"], "completed")
        self.assertEqual(t1["deadline"], "2027-01-15")  # metadata preserved

    def test_force_reset_backs_up(self):
        self.init()
        handoff = self.make_handoffs()[0]
        self.wm_json("ingest-handoff", "--handoff-file", str(handoff))
        self.wm_json("update-state", "--project-id", "PRJ-2026-001",
                     "--complete-task", "T-01")
        payload = self.wm_json("ingest-handoff", "--handoff-file", str(handoff),
                               "--force-reset")
        self.assertEqual(payload["mode"], "force_reset")
        self.assertTrue(Path(payload["backup"]).exists())
        self.assertTrue((Path(payload["backup"]) / "state.json").exists())
        self.assertEqual(self.state()["completed_tasks"], [])

    def test_v10_handoff_still_ingests(self):
        self.init()
        legacy = Path(self.tmp.name) / "legacy.md"
        legacy.write_text(HANDOFF_V10, encoding="utf-8")
        payload = self.wm_json("ingest-handoff", "--handoff-file", str(legacy))
        self.assertEqual(payload["spec_version"], "1.0")
        st = self.state("PRJ-OLD-001")
        self.assertEqual(st["tasks"][0]["deadline"], "2027-01-01")
        self.assertEqual(st["tasks"][0]["dod"], "Done when checked")

    def test_total_tasks_mismatch_and_bad_version_rejected(self):
        self.init()
        bad = Path(self.tmp.name) / "bad.md"
        bad.write_text(HANDOFF_V10.replace("total_tasks: 1", "total_tasks: 5"),
                       encoding="utf-8")
        proc = self.wm("ingest-handoff", "--handoff-file", str(bad), expect=1)
        self.assertIn("total_tasks", proc.stderr)
        bad.write_text(HANDOFF_V10.replace('"1.0"', '"9.9"'), encoding="utf-8")
        proc = self.wm("ingest-handoff", "--handoff-file", str(bad), expect=1)
        self.assertIn("spec_version", proc.stderr)


class TestDigestCycle(WorkspaceCase):
    def setup_two_recipients(self):
        self.init(consent="granted")
        handoffs = self.make_handoffs()
        # Member_01 -> supervisor@example.edu (plan default);
        # Member_03 -> methods-supervisor@example.edu (per-member override).
        # Same project_id, so ingest member 3 into a second workspace project
        # by rewriting the id to simulate a parallel project.
        self.wm_json("ingest-handoff", "--handoff-file", str(handoffs[0]))
        second = Path(self.tmp.name) / "second.md"
        second.write_text(
            handoffs[2].read_text(encoding="utf-8").replace(
                "PRJ-2026-001", "PRJ-2026-002"), encoding="utf-8")
        self.wm_json("ingest-handoff", "--handoff-file", str(second))
        self.wm_json("update-state", "--project-id", "PRJ-2026-001",
                     "--complete-task", "T-01", "--note", "progress")
        self.wm_json("update-state", "--project-id", "PRJ-2026-002",
                     "--note", "started")

    def test_build_does_not_advance_cursor_until_confirm(self):
        self.setup_two_recipients()
        cursor_before = json.loads(
            (self.ws / "mail_outbox/last_sent_cursor.json").read_text())
        payload = self.wm_json("build-3day-digest")
        self.assertFalse(payload["skipped"])
        self.assertEqual(payload["recipient_count"], 2)
        self.assertIn("digest_id", payload)
        # Cursors untouched by build.
        self.assertEqual(json.loads(
            (self.ws / "mail_outbox/last_sent_cursor.json").read_text()),
            cursor_before)
        sent_at_before = self.state()["last_digest_sent_at"]

        # Confirm only one recipient: the other's project must not advance.
        confirm = self.wm_json("confirm-digest-sent",
                               "--digest-id", payload["digest_id"],
                               "--recipient", "supervisor@example.edu")
        self.assertEqual(confirm["confirmed_recipients"],
                         ["supervisor@example.edu"])
        self.assertEqual(confirm["pending_recipients"],
                         ["methods-supervisor@example.edu"])
        self.assertNotEqual(self.state()["last_digest_sent_at"], sent_at_before)
        other = json.loads((self.ws / "projects/PRJ-2026-002/state.json")
                           .read_text(encoding="utf-8"))
        # Confirming again is idempotent (no double sent_count).
        again = self.wm_json("confirm-digest-sent",
                             "--digest-id", payload["digest_id"],
                             "--recipient", "supervisor@example.edu")
        self.assertEqual(again["already_confirmed_recipients"],
                         ["supervisor@example.edu"])
        cursor = json.loads((self.ws / "mail_outbox/last_sent_cursor.json").read_text())
        self.assertEqual(cursor["sent_count"], 1)

        rest = self.wm_json("confirm-digest-sent",
                            "--digest-id", payload["digest_id"])
        self.assertEqual(rest["pending_recipients"], [])
        cursor = json.loads((self.ws / "mail_outbox/last_sent_cursor.json").read_text())
        self.assertEqual(cursor["sent_count"], 2)
        other_after = json.loads((self.ws / "projects/PRJ-2026-002/state.json")
                                 .read_text(encoding="utf-8"))
        self.assertNotEqual(other_after["last_digest_sent_at"],
                            other["last_digest_sent_at"])

    def test_digest_body_has_deadline_and_dod(self):
        self.setup_two_recipients()
        payload = self.wm_json("build-3day-digest")
        body = next(d["body"] for d in payload["digests"]
                    if d["to"] == "supervisor@example.edu")
        self.assertIn("Deadline:", body)
        self.assertIn("DoD:", body)
        self.assertIn("گزارش ۷۲ ساعته", body)

    def test_no_consent_no_digest_then_grant_and_pause(self):
        self.init(consent="not-granted")
        handoff = self.make_handoffs()[0]
        self.wm_json("ingest-handoff", "--handoff-file", str(handoff))
        payload = self.wm_json("build-3day-digest")
        self.assertEqual(payload, {"skipped": True,
                                   "reason": "consent_not_granted",
                                   "recipient_count": 0, "digests": []})
        self.wm_json("set-digest-consent", "--consent", "granted")
        self.assertFalse(self.wm_json("build-3day-digest")["skipped"])
        self.wm_json("pause-digests")
        self.assertEqual(self.wm_json("build-3day-digest")["reason"],
                         "digests_paused")
        self.wm_json("resume-digests")
        self.assertFalse(self.wm_json("build-3day-digest")["skipped"])

    def test_no_active_projects_skips(self):
        self.init(consent="granted")
        payload = self.wm_json("build-3day-digest")
        self.assertEqual(payload["reason"], "no_active_projects")


class TestStateOperations(WorkspaceCase):
    def test_unknown_task_and_bad_tool_level_are_clean_errors(self):
        self.init()
        handoff = self.make_handoffs()[0]
        self.wm_json("ingest-handoff", "--handoff-file", str(handoff))
        proc = self.wm("update-state", "--project-id", "PRJ-2026-001",
                       "--complete-task", "T-99", expect=1)
        self.assertIn("Unknown task_id", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        proc = self.wm("update-state", "--project-id", "PRJ-2026-001",
                       "--tool-level", "zotero", expect=1)
        self.assertIn("--tool-level", proc.stderr)
        proc = self.wm("update-state", "--project-id", "PRJ-2026-001",
                       "--tool-level", "zotero:expert", expect=1)
        self.assertIn("Invalid tool level", proc.stderr)

    def test_mark_complete_idempotent_and_progress_computed(self):
        self.init()
        handoff = self.make_handoffs()[0]
        self.wm_json("ingest-handoff", "--handoff-file", str(handoff))
        self.wm_json("update-state", "--project-id", "PRJ-2026-001",
                     "--complete-task", "T-01")
        self.assertEqual(self.state()["retro_progress_score"], 0.5)
        self.assertEqual(self.state()["progress_source"], "computed")
        self.wm_json("update-state", "--project-id", "PRJ-2026-001",
                     "--mark-project-complete")
        self.wm_json("update-state", "--project-id", "PRJ-2026-001",
                     "--mark-project-complete")
        profile = json.loads((self.ws / "global_profile.json").read_text())
        self.assertEqual(profile["completed_projects_count"], 1)
        self.assertEqual(profile["research_experience"], "experienced")

    def test_manual_progress_override_recorded(self):
        self.init()
        handoff = self.make_handoffs()[0]
        self.wm_json("ingest-handoff", "--handoff-file", str(handoff))
        self.wm_json("update-state", "--project-id", "PRJ-2026-001",
                     "--progress", "0.3")
        self.assertEqual(self.state()["progress_source"], "manual")
        self.assertEqual(self.state()["retro_progress_score"], 0.3)

    def test_missing_profile_is_clean_error(self):
        proc = self.wm("update-state", "--project-id", "X", expect=1)
        self.assertIn("init-profile", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)

    def test_persian_name_researcher_id_unique(self):
        payload = self.init(name="سارا محمدی")
        rid = payload["profile"]["researcher_id"]
        self.assertTrue(rid.startswith("RES-"))
        self.assertNotIn("--", rid)


class TestRegressionGateAndMigrate(WorkspaceCase):
    def test_gate_passes_healthy_and_fails_corrupt(self):
        self.init()
        handoff = self.make_handoffs()[0]
        self.wm_json("ingest-handoff", "--handoff-file", str(handoff))
        self.assertTrue(self.wm_json("regression-gate")["passed"])
        profile_path = self.ws / "global_profile.json"
        profile = json.loads(profile_path.read_text())
        profile["research_experience"] = "guru"  # not in schema enum
        profile_path.write_text(json.dumps(profile), encoding="utf-8")
        proc = self.wm("regression-gate", expect=1)
        self.assertIn("research_experience", proc.stdout)

    def test_gate_fails_when_guardrail_removed(self):
        self.init()
        (self.ws / "living_manual.md").write_text("# Manual\n", encoding="utf-8")
        proc = self.wm("regression-gate", expect=1)
        self.assertIn("zero-ghostwriting", proc.stdout)

    def test_migrate_v10_profile(self):
        self.init(consent="granted")
        profile_path = self.ws / "global_profile.json"
        profile = json.loads(profile_path.read_text())
        del profile["digest_consent"]  # simulate v1.0.0 profile
        profile_path.write_text(json.dumps(profile), encoding="utf-8")
        # v1.0 profile must still load; digest blocked until consent granted.
        self.assertEqual(self.wm_json("build-3day-digest")["reason"],
                         "consent_not_granted")
        payload = self.wm_json("migrate")
        self.assertTrue(payload["changes"])
        migrated = json.loads(profile_path.read_text())
        self.assertFalse(migrated["digest_consent"]["granted"])
        # Idempotent second run.
        self.assertEqual(self.wm_json("migrate")["changes"], [])


class TestEndToEnd(WorkspaceCase):
    def test_plan_to_digest_round_trip(self):
        """Section-5 matrix item: plan -> ZIP -> ingest -> digest, fields intact."""
        self.init(consent="granted")
        handoff = self.make_handoffs()[0]
        self.wm_json("ingest-handoff", "--handoff-file", str(handoff))
        self.wm_json("update-state", "--project-id", "PRJ-2026-001",
                     "--complete-task", "T-01", "--current-task", "T-02",
                     "--concept", "blinded screening", "--note", "week 1")
        payload = self.wm_json("build-3day-digest")
        body = payload["digests"][0]["body"]
        self.assertIn("T-02", body)
        self.assertIn("2027-02-15", body)          # deadline survived
        self.assertIn("conflicts resolved", body)  # DoD survived
        self.assertIn("blinded screening", body)
        self.assertTrue(self.wm_json("regression-gate")["passed"])


if __name__ == "__main__":
    unittest.main()
