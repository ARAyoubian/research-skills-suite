"""Tests for skills/team-coordinator/scripts/package_team_outputs.py (WP-04, WP-05 writer, WP-06)."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/team-coordinator/scripts/package_team_outputs.py"
EXAMPLE_PLAN = ROOT / "examples/team_plan.json"


def base_plan():
    return json.loads(EXAMPLE_PLAN.read_text(encoding="utf-8"))


def run_package(plan, tmp):
    plan_path = Path(tmp) / "plan.json"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    out = Path(tmp) / "out"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--plan-json", str(plan_path),
         "--out-dir", str(out)],
        capture_output=True, text=True)
    return proc, out


class TestPackageTeamOutputs(unittest.TestCase):
    def test_example_plan_packages_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, out = run_package(base_plan(), tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["spec_version"], "1.1")
            self.assertEqual(payload["warnings"], [])
            self.assertEqual(len(payload["member_zips"]), 3)
            # Persian member name survives in the ZIP filename.
            self.assertTrue(any("سارا" in z for z in payload["member_zips"]))
            for z in payload["member_zips"]:
                with zipfile.ZipFile(z) as zf:
                    self.assertEqual(
                        sorted(zf.namelist()),
                        ["01_Researcher_Action_Guide.md",
                         "02_For_Researching_Assistant.md"])

    def test_expected_outputs_match_example(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, out = run_package(base_plan(), tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            expected = (ROOT / "examples/expected/00_Coordinator_Master_Plan.md"
                        ).read_text(encoding="utf-8")
            actual = (out / "00_Coordinator_Master_Plan.md").read_text(encoding="utf-8")
            self.assertEqual(actual, expected)

    def test_missing_dod_is_aggregated_error(self):
        plan = base_plan()
        del plan["members"][0]["tasks"][0]["dod"]
        del plan["members"][1]["tasks"][0]["deadline"]
        with tempfile.TemporaryDirectory() as tmp:
            proc, _ = run_package(plan, tmp)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("dod", proc.stderr)
            self.assertIn("deadline", proc.stderr)  # both errors, not just first
            self.assertNotIn("Traceback", proc.stderr)

    def test_duplicate_slot_and_task_id(self):
        plan = base_plan()
        plan["members"][1]["slot"] = plan["members"][0]["slot"]
        plan["members"][1]["tasks"][0]["task_id"] = "T-01"
        with tempfile.TemporaryDirectory() as tmp:
            proc, _ = run_package(plan, tmp)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("duplicate member slot", proc.stderr)
            self.assertIn("duplicate task_id", proc.stderr)

    def test_dependency_cycle_and_unknown_reference(self):
        plan = base_plan()
        plan["members"][0]["tasks"][0]["depends_on"] = ["T-02"]
        plan["members"][0]["tasks"][1]["depends_on"] = ["T-01", "T-99"]
        with tempfile.TemporaryDirectory() as tmp:
            proc, _ = run_package(plan, tmp)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("cycle", proc.stderr)
            self.assertIn("T-99", proc.stderr)

    def test_bad_email_url_and_objectives_type(self):
        plan = base_plan()
        plan["report_email"] = "not-an-email"
        plan["guideline_url"] = "notaurl"
        plan["objectives"] = "a single string, not a list"
        with tempfile.TemporaryDirectory() as tmp:
            proc, _ = run_package(plan, tmp)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("report_email", proc.stderr)
            self.assertIn("guideline_url", proc.stderr)
            self.assertIn("objectives", proc.stderr)

    def test_unknown_credit_role_warns_not_fails(self):
        plan = base_plan()
        plan["members"][0]["credit_roles"] = ["Chief Everything Officer (lead)"]
        with tempfile.TemporaryDirectory() as tmp:
            proc, _ = run_package(plan, tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("warning", proc.stderr)
            self.assertEqual(len(json.loads(proc.stdout)["warnings"]), 1)

    def test_persian_quotes_colons_pipes_and_duplicate_names(self):
        plan = base_plan()
        plan["project_title"] = 'عنوان «پژوهش»: بررسی "کیفیت" | بخش اول'
        plan["members"][1]["name"] = plan["members"][0]["name"]  # duplicate name
        plan["members"][0]["credit_roles"] = ["Methodology (lead)"]
        plan["members"][0]["handoff_dependencies"] = "وابستگی | با پایپ"
        with tempfile.TemporaryDirectory() as tmp:
            proc, out = run_package(plan, tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            zips = json.loads(proc.stdout)["member_zips"]
            self.assertEqual(len(set(zips)), 3)  # distinct filenames
            master = (out / "00_Coordinator_Master_Plan.md").read_text(encoding="utf-8")
            # Table row for member 1 must keep its 5 cells: escaped pipe present.
            self.assertIn("\\|", master)
            with zipfile.ZipFile(zips[0]) as zf:
                handoff = zf.read("02_For_Researching_Assistant.md").decode("utf-8")
            self.assertIn('spec_version: "1.1"', handoff)
            # Title is JSON-quoted in frontmatter, so embedded quotes are escaped.
            self.assertIn('\\"', handoff)


if __name__ == "__main__":
    unittest.main()
