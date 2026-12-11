"""Same-version forward model is intentionally isolated from normal journals."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
from catalog_index import CatalogError
from profile_metadata_recovery import classify_forward


class MetadataRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.version = "0.0.6"
        self.old = (self.version, "a" * 64)
        self.new = (self.version, "b" * 64)
        common = {"id": "alpha", "version": self.version, "tree": "c" * 40,
                  "raw_sha256": "d" * 64}
        self.record = {"id": "alpha", "kind": "SAME_VERSION_METADATA_REVIEW",
                       "installed": {"version": self.version, "tree": "c" * 40, "ref": "main"},
                       "old_proof": {**common, "ref": "main", "stage_sha256": self.old[1]},
                       "new_proof": {**common, "ref": "refs/tags/alpha/v0.0.6",
                                     "stage_sha256": self.new[1]}}

    def observe(self, phase, layout):
        result = classify_forward(self.record, phase, layout)
        self.assertEqual(result["status"], "METADATA_FORWARD_MODEL_ONLY")
        self.assertEqual(result["decision"], "BLOCKED")
        self.assertFalse(result["apply_authorized"])
        self.assertEqual(result["evidence"], "CALLER_SUPPLIED_NOT_VERIFIED")
        return result["state"]

    def test_equal_version_distinct_digests_and_valid_boundaries(self):
        cases = [
            ("PREPARED", (self.old, self.new, None), "NOT_STARTED"),
            ("PREPARED", (None, self.new, self.old), "OLD_IN_BACKUP"),
            ("OLD_MOVED", (None, self.new, self.old), "OLD_IN_BACKUP"),
            ("OLD_MOVED", (self.new, None, self.old), "NEW_PRESENT_OLD_RETAINED"),
            ("NEW_MOVED", (self.new, None, self.old), "NEW_PRESENT_OLD_RETAINED"),
            ("VERIFIED", (self.new, None, self.old), "NEW_PRESENT_OLD_RETAINED"),
        ]
        for phase, layout, expected in cases:
            with self.subTest(phase=phase, layout=layout):
                self.assertEqual(self.observe(phase, layout), expected)

    def test_unexpected_and_duplicated_snapshots_are_ambiguous(self):
        for layout in ((self.old, self.old, None), (self.new, self.new, self.old),
                       (self.new, None, None), ((self.version, "f" * 64), self.new, None)):
            with self.subTest(layout=layout):
                self.assertEqual(self.observe("PREPARED", layout), "AMBIGUOUS")

    def test_two_step_journal_lag_is_ambiguous(self):
        self.assertEqual(self.observe("PREPARED", (self.new, None, self.old)), "AMBIGUOUS")

    def test_wrong_version_rejected_as_other(self):
        self.assertEqual(self.observe("PREPARED", (("0.0.5", self.old[1]), self.new, None)),
                         "AMBIGUOUS")

    def test_changed_raw_or_equal_installed_digest_refused(self):
        for field, value in (("raw_sha256", "e" * 64), ("stage_sha256", self.old[1])):
            with self.subTest(field=field):
                original = self.record["new_proof"][field]
                self.record["new_proof"][field] = value
                with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_DIGESTS"):
                    self.observe("PREPARED", (self.old, self.new, None))
                self.record["new_proof"][field] = original

    def test_different_tree_or_version_refused(self):
        for field, value in (("tree", "e" * 40), ("version", "0.0.7")):
            with self.subTest(field=field):
                original = self.record["new_proof"][field]
                self.record["new_proof"][field] = value
                with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_IDENTITY"):
                    self.observe("PREPARED", (self.old, self.new, None))
                self.record["new_proof"][field] = original

    def test_ordinary_plan_and_unknown_phase_refused(self):
        with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_INPUT"):
            self.observe("ROLLBACK", (self.old, self.new, None))
        self.record["kind"] = "UPGRADE_REVIEW"
        with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_KIND"):
            self.observe("PREPARED", (self.old, self.new, None))


if __name__ == "__main__":
    unittest.main()
