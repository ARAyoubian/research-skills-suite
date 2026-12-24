"""Offline tests for guideline packs, curriculum modules, tool catalog.

No network: live link checking is manual/scheduled only
(check_tool_links.py --live).
"""

import json
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills/team-coordinator/scripts"))
sys.path.insert(0, str(ROOT / "skills/researching-assistant/scripts"))

import check_tool_links  # noqa: E402
import guideline_pack  # noqa: E402
import package_team_outputs  # noqa: E402

CURRICULUM = (ROOT / "skills/researching-assistant/references/curriculum")


class TestGuidelinePacks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packs = guideline_pack.load_packs()

    def test_six_packs_present(self):
        self.assertEqual(set(self.packs),
                         {"prisma-2020", "tripod-ai", "strobe",
                          "claim-2024", "consort-2025", "quadas-3"})

    def test_quadas3_is_appraisal_pack_with_judgments(self):
        pack = self.packs["quadas-3"]
        self.assertEqual(pack.get("pack_type"), "appraisal")
        for item in pack["items"]:
            self.assertTrue(item["judgment_options"], item["id"])
            self.assertTrue(item["rationale_requirement"].strip(),
                            item["id"])
        broken = json.loads(json.dumps(pack))
        del broken["items"][0]["judgment_options"]
        broken["items"][1]["rationale_requirement"] = ""
        errors = guideline_pack.validate_pack(broken)
        self.assertEqual(len(errors), 2)

    def test_all_packs_valid_full_coverage(self):
        for gid, pack in self.packs.items():
            with self.subTest(guideline=gid):
                self.assertEqual(guideline_pack.validate_pack(pack), [])
        report = guideline_pack.coverage_report(self.packs)
        for gid, row in report.items():
            with self.subTest(guideline=gid):
                self.assertEqual(row["coverage_percent"], 100.0)
                self.assertEqual(row["covered_items"],
                                 row["declared_items"])
                self.assertEqual(row["covered_subitems"],
                                 row["declared_subitems"])

    def test_validator_catches_missing_item(self):
        pack = json.loads(json.dumps(self.packs["strobe"]))
        pack["items"] = pack["items"][:-1]
        errors = guideline_pack.validate_pack(pack)
        self.assertTrue(any("missing top-level" in e or "covers" in e
                            for e in errors))

    def test_validator_catches_bad_references(self):
        pack = json.loads(json.dumps(self.packs["prisma-2020"]))
        pack["items"][0]["phase"] = "whenever"
        pack["items"][0]["curriculum_module"] = "mod-nope"
        pack["items"][0]["credit_roles"] = ["Chief Everything Officer"]
        errors = guideline_pack.validate_pack(pack)
        self.assertEqual(len(errors), 3)

    def test_checklist_assignment_status(self):
        pack = self.packs["prisma-2020"]
        first_id = pack["items"][0]["id"]
        plan = {"members": [{"slot": "Member_01", "tasks": [
            {"task_id": "T-01", "guideline_items": [first_id]}]}]}
        rows = guideline_pack.build_checklist(pack, plan)
        self.assertEqual(len(rows), len(pack["items"]))
        self.assertEqual(rows[0]["status"], "assigned")
        self.assertEqual(rows[0]["owner"], "Member_01")
        self.assertTrue(all(r["status"] == "unassigned" for r in rows[1:]))
        md = guideline_pack.render_checklist_markdown(pack, plan)
        self.assertIn("Guideline Checklist: PRISMA 2020", md)
        self.assertIn(pack["checklist_url"], md)


class TestPlanGuidelineIntegration(unittest.TestCase):
    def _plan(self, **overrides):
        plan = json.loads(
            (ROOT / "examples/team_plan.json").read_text(encoding="utf-8"))
        plan.update(overrides)
        return plan

    def test_example_plan_still_valid_without_guideline_id(self):
        plan = self._plan()
        plan.pop("guideline_id", None)
        for m in plan["members"]:
            for t in m["tasks"]:
                t.pop("guideline_items", None)
        package_team_outputs.validate_plan(plan)  # must not raise
        master = package_team_outputs.render_master_plan(plan)
        self.assertNotIn("Guideline Checklist", master)

    def test_example_plan_with_guideline_id_renders_checklist(self):
        plan = self._plan()
        self.assertEqual(plan.get("guideline_id"), "prisma-2020")
        package_team_outputs.validate_plan(plan)
        master = package_team_outputs.render_master_plan(plan)
        self.assertIn("Guideline Checklist: PRISMA 2020", master)
        self.assertIn("assigned", master)

    def test_unknown_guideline_item_rejected(self):
        plan = self._plan()
        plan["members"][0]["tasks"][0]["guideline_items"] = ["PRISMA-999"]
        with self.assertRaises(ValueError):
            package_team_outputs.validate_plan(plan)

    def test_unknown_guideline_id_rejected(self):
        plan = self._plan(guideline_id="consort-2099")
        with self.assertRaises(ValueError):
            package_team_outputs.validate_plan(plan)

    def test_new_packs_usable_in_plan(self):
        for gid, item_id, heading in [
                ("claim-2024", "CLAIM-1", "CLAIM 2024"),
                ("consort-2025", None, "CONSORT 2025"),
                ("quadas-3", "QUADAS3-1", "QUADAS-3")]:
            with self.subTest(guideline=gid):
                plan = self._plan(guideline_id=gid)
                pack = guideline_pack.load_packs()[gid]
                first = item_id or pack["items"][0]["id"]
                for m in plan["members"]:
                    for t in m["tasks"]:
                        t.pop("guideline_items", None)
                plan["members"][0]["tasks"][0]["guideline_items"] = [first]
                package_team_outputs.validate_plan(plan)
                master = package_team_outputs.render_master_plan(plan)
                self.assertIn(f"Guideline Checklist: {heading}", master)


class TestCurriculum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads(
            (CURRICULUM / "modules.json").read_text(encoding="utf-8"))
        cls.fa = json.loads(
            (CURRICULUM / "modules.fa.json").read_text(encoding="utf-8"))

    def test_modules_complete_and_match_validator_enum(self):
        ids = [m["id"] for m in self.core["modules"]]
        self.assertEqual(set(ids), guideline_pack.CURRICULUM_MODULES)
        for module in self.core["modules"]:
            for field in ["title", "objective", "prerequisite",
                          "explanation", "exercise", "exercise_output",
                          "common_error", "pass_criterion"]:
                self.assertTrue(module[field].strip(),
                                f"{module['id']}.{field}")
            self.assertTrue(module["sources"])
            for source in module["sources"]:
                self.assertTrue(source["url"].startswith("https://"))

    def test_persian_layer_covers_every_module(self):
        core_ids = {m["id"] for m in self.core["modules"]}
        fa_ids = {m["id"] for m in self.fa["modules"]}
        self.assertEqual(core_ids, fa_ids)
        for module in self.fa["modules"]:
            for field in ["title_fa", "objective_fa", "explanation_fa"]:
                self.assertTrue(module[field].strip(),
                                f"{module['id']}.{field}")

    def test_every_module_linked_from_some_guideline_item(self):
        packs = guideline_pack.load_packs()
        linked = {item["curriculum_module"]
                  for pack in packs.values() for item in pack["items"]}
        self.assertEqual(linked, guideline_pack.CURRICULUM_MODULES)


class TestToolCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = check_tool_links.load_catalog()

    def test_structure_valid_50_tools_100_tutorials(self):
        self.assertEqual(
            check_tool_links.validate_structure(self.catalog), [])
        self.assertEqual(len(self.catalog["tools"]), 50)
        self.assertEqual(
            sum(len(t["tutorials"]) for t in self.catalog["tools"]), 100)

    def test_every_tool_verified_with_date_and_status(self):
        for tool in self.catalog["tools"]:
            self.assertIn(tool["verification_status"],
                          {"verified", "unverified"})
            date.fromisoformat(tool["last_verified"])  # must parse

    def test_freshness_flags_stale(self):
        catalog = json.loads(json.dumps(self.catalog))
        catalog["tools"][0]["last_verified"] = "2020-01-01"
        catalog["tools"][0]["verification_status"] = "verified"
        report = check_tool_links.freshness_report(
            catalog, today=date(2026, 12, 24), max_age_days=90)
        self.assertIn(catalog["tools"][0]["id"],
                      [row["id"] for row in report["stale"]])

    def test_structure_catches_bad_cost_tier(self):
        catalog = json.loads(json.dumps(self.catalog))
        catalog["tools"][0]["cost_tier"] = "gratis-ish"
        errors = check_tool_links.validate_structure(catalog)
        self.assertTrue(any("cost_tier" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
