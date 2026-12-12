"""Same-version forward model is intentionally isolated from normal journals."""
import itertools
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
from catalog_index import CatalogError, REPO, REPO_ID
import profile_migration as migration
import profile_lock as lock
from profile_metadata_recovery import classify_cancel, classify_forward, classify_reverse


class MetadataRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.version = "0.0.6"
        self.old = (self.version, "a" * 64)
        self.new = (self.version, "b" * 64)
        common = {"id": "alpha", "version": self.version, "tree": "c" * 40,
                  "raw_sha256": "d" * 64}
        self.record = {"id": "alpha", "kind": "SAME_VERSION_METADATA_REVIEW",
                       "installed": {"version": self.version, "tree": "c" * 40, "ref": "main",
                                     "pin": None, "metadata_kind": "FLOATING_MAIN_METADATA",
                                     "source": REPO, "repository_id": None},
                       "historical_anchor": {"ref": "refs/tags/v0.1.1",
                                             "tag_object": "1" * 40, "commit": "2" * 40},
                       "observed_main_commit": "3" * 40,
                       "old_proof": {**common, "ref": "main", "stage_sha256": self.old[1],
                                     "tag_object": "1" * 40, "commit": "2" * 40},
                       "new_proof": {**common, "ref": "refs/tags/alpha/v0.0.6",
                                     "stage_sha256": self.new[1], "tag_object": "4" * 40,
                                     "commit": "5" * 40}}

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


    def test_complete_forward_state_matrix(self):
        accepted = {
            ("PREPARED", ("OLD", "NEW", "ABSENT")): "NOT_STARTED",
            ("PREPARED", ("ABSENT", "NEW", "OLD")): "OLD_IN_BACKUP",
            ("OLD_MOVED", ("ABSENT", "NEW", "OLD")): "OLD_IN_BACKUP",
            ("OLD_MOVED", ("NEW", "ABSENT", "OLD")): "NEW_PRESENT_OLD_RETAINED",
            ("NEW_MOVED", ("NEW", "ABSENT", "OLD")): "NEW_PRESENT_OLD_RETAINED",
            ("VERIFIED", ("NEW", "ABSENT", "OLD")): "NEW_PRESENT_OLD_RETAINED",
        }
        values = {"OLD": self.old, "NEW": self.new, "ABSENT": None,
                  "OTHER": (self.version, "f" * 64)}
        for phase in ("PREPARED", "OLD_MOVED", "NEW_MOVED", "VERIFIED"):
            for labels in itertools.product(values, repeat=3):
                with self.subTest(phase=phase, labels=labels):
                    layout = tuple(values[label] for label in labels)
                    self.assertEqual(self.observe(phase, layout),
                                     accepted.get((phase, labels), "AMBIGUOUS"))

    def test_pinned_same_version_requires_same_tag_object_and_commit(self):
        target = self.record["new_proof"]
        self.record["installed"].update(ref=target["ref"], pin=target["ref"],
                                       metadata_kind="PINNED_METADATA")
        self.record["old_proof"].update(ref=target["ref"], tag_object=target["tag_object"],
                                       commit=target["commit"])
        self.assertEqual(self.observe("PREPARED", (self.old, self.new, None)), "NOT_STARTED")
        self.record["old_proof"]["commit"] = "9" * 40
        with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_PIN"):
            self.observe("PREPARED", (self.old, self.new, None))

    def test_floating_anchor_mismatch_refused(self):
        self.record["historical_anchor"]["commit"] = "9" * 40
        with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_FLOATING"):
            self.observe("PREPARED", (self.old, self.new, None))

    def test_unknown_source_and_metadata_kind_refused(self):
        installed = self.record["installed"]
        installed["source"] = "unrelated/fixture"
        with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_SOURCE"):
            self.observe("PREPARED", (self.old, self.new, None))
        installed["source"] = REPO
        installed["metadata_kind"] = "UNKNOWN"
        with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_METADATA_KIND"):
            self.observe("PREPARED", (self.old, self.new, None))


    def test_complete_reverse_state_matrix(self):
        accepted = {
            ("PREPARED", ("NEW", "ABSENT", "OLD")): "ROLLBACK_NOT_STARTED",
            ("PREPARED", ("ABSENT", "NEW", "OLD")): "DISPLACED_NEW_RETAINED",
            ("OLD_MOVED", ("ABSENT", "NEW", "OLD")): "DISPLACED_NEW_RETAINED",
            ("OLD_MOVED", ("OLD", "NEW", "ABSENT")): "OLD_RESTORED_NEW_RETAINED",
            ("NEW_MOVED", ("OLD", "NEW", "ABSENT")): "OLD_RESTORED_NEW_RETAINED",
            ("VERIFIED", ("OLD", "NEW", "ABSENT")): "OLD_RESTORED_NEW_RETAINED",
        }
        values = {"OLD": self.old, "NEW": self.new, "ABSENT": None,
                  "OTHER": (self.version, "f" * 64)}
        for phase in ("PREPARED", "OLD_MOVED", "NEW_MOVED", "VERIFIED"):
            for labels in itertools.product(values, repeat=3):
                with self.subTest(phase=phase, labels=labels):
                    layout = tuple(values[label] for label in labels)
                    result = classify_reverse(self.record, "VERIFIED", phase, layout)
                    self.assertEqual(result["state"], accepted.get((phase, labels), "AMBIGUOUS"))
                    self.assertEqual(result["status"], "METADATA_REVERSE_MODEL_ONLY")
                    self.assertEqual(result["layout"], dict(zip(("profile", "stage", "backup"), labels)))
                    self.assertEqual(result["decision"], "BLOCKED")
                    self.assertFalse(result["apply_authorized"])
                    self.assertEqual(result["forward_journal_preservation"], "REQUIRED_NOT_VERIFIED")

    def test_reverse_requires_verified_forward_boundary(self):
        for phase in ("PREPARED", "OLD_MOVED", "NEW_MOVED", None):
            with self.subTest(phase=phase):
                with self.assertRaisesRegex(CatalogError, "METADATA_REVERSE_FORWARD_PHASE"):
                    classify_reverse(self.record, phase, "PREPARED", (self.new, None, self.old))

    def test_reverse_reuses_identity_and_digest_checks(self):
        self.record["new_proof"]["stage_sha256"] = self.old[1]
        with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_DIGESTS"):
            classify_reverse(self.record, "VERIFIED", "PREPARED", (self.new, None, self.old))

    def test_reverse_unknown_phase_refused(self):
        with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_INPUT"):
            classify_reverse(self.record, "VERIFIED", "CANCELLED", (self.new, None, self.old))


    def test_complete_cancel_state_matrix(self):
        accepted = {
            ("PREPARED", ("ABSENT", "NEW", "OLD")): "CANCEL_READY",
            ("PREPARED", ("OLD", "NEW", "ABSENT")): "CANCELLED",
            ("VERIFIED", ("OLD", "NEW", "ABSENT")): "CANCELLED",
        }
        values = {"OLD": self.old, "NEW": self.new, "ABSENT": None,
                  "OTHER": (self.version, "f" * 64)}
        for forward in ("PREPARED", "OLD_MOVED"):
            for phase in ("PREPARED", "VERIFIED"):
                for labels in itertools.product(values, repeat=3):
                    with self.subTest(forward=forward, phase=phase, labels=labels):
                        snapshots = tuple(values[label] for label in labels)
                        result = classify_cancel(self.record, forward, phase, snapshots)
                        self.assertEqual(result["state"], accepted.get((phase, labels), "AMBIGUOUS"))
                        self.assertEqual(result["status"], "METADATA_CANCEL_MODEL_ONLY")
                        self.assertEqual(result["forward_phase"], forward)
                        self.assertEqual(result["decision"], "BLOCKED")
                        self.assertEqual(result["forward_journal_preservation"], "REQUIRED_NOT_VERIFIED")
                        self.assertFalse(result["apply_authorized"])

    def test_cancel_rejects_late_forward_phases(self):
        for phase in ("NEW_MOVED", "VERIFIED", None):
            with self.subTest(phase=phase):
                with self.assertRaisesRegex(CatalogError, "METADATA_CANCEL_FORWARD_PHASE"):
                    classify_cancel(self.record, phase, "PREPARED", (self.new, None, self.old))

    def test_cancel_rejects_invalid_cancel_phases(self):
        for phase in ("OLD_MOVED", "NEW_MOVED", None):
            with self.subTest(phase=phase):
                with self.assertRaisesRegex(CatalogError, "METADATA_CANCEL_PHASE"):
                    classify_cancel(self.record, "PREPARED", phase, (self.old, self.new, None))

    def test_cancel_reuses_identity_and_digest_checks(self):
        self.record["new_proof"]["stage_sha256"] = self.old[1]
        with self.assertRaisesRegex(CatalogError, "METADATA_RECOVERY_DIGESTS"):
            classify_cancel(self.record, "PREPARED", "PREPARED", (self.old, self.new, None))


    def test_lock_restore_noop_when_only_installed_file_metadata_changes(self):
        # Supplied synthetic plan: same canonical pin, same lock row, distinct
        # installed file digests (e.g. added repo ID in SKILL.md).
        target = self.record["new_proof"]
        self.record["installed"].update(ref=target["ref"], pin=target["ref"],
                                       metadata_kind="PINNED_METADATA")
        self.record["old_proof"].update(ref=target["ref"], tag_object=target["tag_object"],
                                        commit=target["commit"])
        entry = {"source": REPO, "sourceType": "github",
                 "sourceUrl": "https://github.com/" + REPO + ".git",
                 "skillPath": "skills/alpha/SKILL.md", "skillFolderHash": target["tree"],
                 "pinnedRef": target["ref"], "installedAt": "same", "updatedAt": "same"}
        before = lock.encoded({"version": 3, "skills": {"alpha": entry}})
        report = {"schema_version": 1, "status": "HISTORICAL_MIGRATION_PLAN_ONLY",
                  "repository": REPO, "repository_id": REPO_ID, "selection": "EXPLICIT",
                  "selected_count": 1, "records": [self.record], "decision": "BLOCKED",
                  "reason": "MIGRATION_APPLY_NOT_IMPLEMENTED", "apply_authorized": False,
                  "current_lock_sha256": lock.dig(before), "incoming_lock_sha256": lock.dig(before),
                  "desired_lock_sha256": lock.dig(before)}
        report["plan_sha256"] = migration.fingerprint(report)
        result = migration.model_same_version_lock_restore(migration.canonical(report),
                                                           before, before, before)
        self.assertEqual(result["lock_change"], "NOOP")
        self.assertEqual(result["restore_lock_sha256"], lock.dig(before))
        self.assertFalse(result["apply_authorized"])
        self.assertEqual(result["file_recovery"], "NOT_VERIFIED")
        raw = migration.canonical(report)
        outcome = migration.model_same_version_lock_recovery(raw, before, before,
                                                              (before, None, None), None)
        self.assertEqual(outcome["lock_phase"], "NOOP")
        self.assertFalse(outcome["apply_authorized"])
        for phase, snapshots, complete in (
                (None, (self.new, None, self.old), False),
                ("VERIFIED", (self.old, self.new, None), True)):
            batch = migration.model_same_version_reverse_batch(
                raw, before, before, (before, None, None), None,
                {"alpha": {"forward_phase": "VERIFIED", "reverse_phase": phase,
                           "snapshots": snapshots}})
            self.assertEqual(batch["lock_phase"], "NOOP")
            self.assertEqual(batch["supplied_files_complete"], complete)
            self.assertFalse(batch["apply_authorized"])
        for snapshots, receipt in (((before, before, None), None),
                                   ((before, None, None), lock.change_receipt(before, before)),
                                   ((None, before, before), None)):
            with self.assertRaisesRegex(CatalogError, "TRANSACTION_NOOP_LAYOUT"):
                migration.model_same_version_lock_recovery(raw, before, before, snapshots, receipt)


if __name__ == "__main__":
    unittest.main()
