"""Native Windows cooperative exclusion, never a production profile test."""
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
from profile_exclusion_fixture import run_exclusion_fixture


@unittest.skipUnless(os.name == "nt", "requires native Windows")
class ExclusionFixtureTests(unittest.TestCase):
    def assert_observed(self, result, exit_kind):
        self.assertEqual(result["status"], "COOPERATIVE_EXCLUSION_FIXTURE_OBSERVED")
        self.assertEqual(result["contender"], "DENIED")
        self.assertEqual(result["repeat_contender"], "DENIED")
        self.assertEqual(result["independent_scope"], "ACQUIRED")
        self.assertEqual(result["after_exit"], "ACQUIRED")
        self.assertEqual(result["exit_kind"], exit_kind)
        self.assertTrue(result["marker_preserved"])
        self.assertEqual(result["noncooperating_write"], "OBSERVED")
        self.assertEqual(result["profile_exclusive_access"], "NOT_VERIFIED")
        self.assertFalse(result["apply_authorized"])

    def test_native_normal_release(self):
        self.assert_observed(run_exclusion_fixture(), "NORMAL")

    def test_native_forced_exit_release(self):
        self.assert_observed(run_exclusion_fixture(terminate=True), "PROCESS_KILLED")


if __name__ == "__main__":
    unittest.main()
