"""Fixed scenario-pack regressions; no model or Git operations."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import skill_lift_pilot as pilot
import skill_lift as lift


class PilotPlanTests(unittest.TestCase):
    def setUp(self):
        self.pack = pilot.read_json(pilot.PACK, pilot.evidence.MAX_BYTES)
        self.context = {name: "synthetic-" + name for name in pilot.CONTEXT_FIELDS}

    def plan(self):
        return pilot.prepare(self.pack, self.context)

    def test_six_pairs_twelve_trials_and_balanced_order(self):
        report = self.plan()
        self.assertEqual(report["pairs_planned"], 6)
        self.assertEqual(report["trials_planned"], 12)
        self.assertEqual(sum(row["first_arm"] == "with" for row in report["plan"]["pairs"]), 3)
        self.assertEqual(lift.plan_identity(report["plan"])[0], report["plan_sha256"])
        self.assertEqual(report["actual_execution"], "NOT_VERIFIED")

    def test_empty_results_never_produce_lift(self):
        report = self.plan()
        result = lift.summarize(report["plan"], {"schema_version": 1,
            "plan_sha256": report["plan_sha256"], "trials": []})
        self.assertIsNone(result["lift_pp"])
        self.assertEqual(result["pairs_complete"], 0)

    def test_prompt_change_changes_plan(self):
        before = self.plan()
        self.pack["cases"][0]["prompt"] += " Changed."
        self.assertNotEqual(before["plan_sha256"], self.plan()["plan_sha256"])

    def test_rubric_change_changes_plan(self):
        before = self.plan()
        self.pack["cases"][0]["rubric"]["required"].append("different scoring rule")
        self.assertNotEqual(before["plan_sha256"], self.plan()["plan_sha256"])

    def test_context_change_changes_plan(self):
        before = self.plan()
        self.context["model_version"] = "different"
        self.assertNotEqual(before["plan_sha256"], self.plan()["plan_sha256"])

    def test_incomplete_context_rejected(self):
        self.context["model_version"] = "NOT_VERIFIED"
        with self.assertRaisesRegex(lift.LiftError, "LIFT_CONTEXT_UNSPECIFIED"):
            self.plan()

    def test_missing_case_rejected(self):
        self.pack["cases"].pop()
        with self.assertRaisesRegex(lift.LiftError, "LIFT_PACK_CASES"):
            self.plan()

    def test_unbalanced_order_rejected(self):
        self.pack["cases"][0]["first_arm"] = "with"
        with self.assertRaisesRegex(lift.LiftError, "LIFT_PACK_ORDER"):
            self.plan()

    def test_duplicate_pair_rejected(self):
        self.pack["cases"][1]["id"] = self.pack["cases"][0]["id"]
        with self.assertRaisesRegex(lift.LiftError, "LIFT_PAIR"):
            self.plan()

    def test_wrong_subject_rejected(self):
        self.pack["subject"]["skill"]["tree"] = "0" * 40
        with self.assertRaisesRegex(lift.LiftError, "LIFT_PACK_SUBJECT"):
            self.plan()

    def test_missing_rubric_requirements_rejected(self):
        self.pack["cases"][0]["rubric"]["required"] = []
        with self.assertRaisesRegex(lift.LiftError, "LIFT_PACK_RUBRIC"):
            self.plan()

    def test_unknown_case_rejected(self):
        self.pack["cases"][0]["id"] = "other"
        with self.assertRaisesRegex(lift.LiftError, "LIFT_PACK_CASE_IDS"):
            self.plan()

    def test_irrelevant_activation_control_rejected(self):
        self.pack["cases"][-1]["rubric"]["activation_expected"] = "OBSERVED"
        with self.assertRaisesRegex(lift.LiftError, "LIFT_PACK_RUBRIC"):
            self.plan()

    def test_trial_input_excludes_rubric_and_operator_metadata(self):
        for case in self.pack["cases"]:
            with self.subTest(case=case["id"]):
                payload = pilot.trial_input(self.pack, self.context, case["id"],
                                            expected_plan_sha256=self.plan()["plan_sha256"])
                self.assertEqual(set(payload), {"language", "fixture", "prompt"})
                self.assertEqual(payload["prompt"], case["prompt"])
                self.assertEqual(payload["fixture"], case["fixture"])
                pair = next(row for row in self.plan()["plan"]["pairs"] if row["id"] == case["id"])
                self.assertEqual(pilot.sha(payload), pair["fixture_sha256"])

    def test_trial_input_rejects_unknown_case(self):
        with self.assertRaisesRegex(lift.LiftError, "LIFT_PACK_CASE_IDS"):
            pilot.trial_input(self.pack, self.context, "unplanned",
                              expected_plan_sha256=self.plan()["plan_sha256"])

    def test_trial_input_requires_complete_context(self):
        frozen = self.plan()["plan_sha256"]
        self.context["model_version"] = "NOT_VERIFIED"
        with self.assertRaisesRegex(lift.LiftError, "LIFT_CONTEXT_UNSPECIFIED"):
            pilot.trial_input(self.pack, self.context, "unfinished-99",
                              expected_plan_sha256=frozen)

    def test_trial_input_rejects_changed_prompt_after_freeze(self):
        frozen = self.plan()["plan_sha256"]
        self.pack["cases"][0]["prompt"] += " Changed after freeze."
        with self.assertRaisesRegex(lift.LiftError, "LIFT_FROZEN_PLAN_MISMATCH"):
            pilot.trial_input(self.pack, self.context, "unfinished-99",
                              expected_plan_sha256=frozen)

    def test_trial_input_rejects_changed_rubric_after_freeze(self):
        frozen = self.plan()["plan_sha256"]
        self.pack["cases"][0]["rubric"]["required"].append("different scoring rule")
        with self.assertRaisesRegex(lift.LiftError, "LIFT_FROZEN_PLAN_MISMATCH"):
            pilot.trial_input(self.pack, self.context, "unfinished-99",
                              expected_plan_sha256=frozen)

    def test_trial_input_rejects_changed_context_after_freeze(self):
        frozen = self.plan()["plan_sha256"]
        self.context["model_version"] = "different"
        with self.assertRaisesRegex(lift.LiftError, "LIFT_FROZEN_PLAN_MISMATCH"):
            pilot.trial_input(self.pack, self.context, "unfinished-99",
                              expected_plan_sha256=frozen)

    def test_trial_input_rejects_invalid_frozen_digest(self):
        for value in (None, "", "0" * 64):
            with self.subTest(value=value):
                with self.assertRaisesRegex(lift.LiftError, "LIFT_FROZEN_PLAN_MISMATCH"):
                    pilot.trial_input(self.pack, self.context, "unfinished-99",
                                      expected_plan_sha256=value)
