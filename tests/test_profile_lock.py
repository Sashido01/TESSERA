"""Lockfile merge and interruption tests on exclusively owned fixture roots."""
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
from catalog_index import CatalogError, REPO
import profile_lock as l


def pin(name, version, tree):
    return {"id": name, "path": "skills/" + name, "version": version,
            "ref": "refs/tags/" + name + "/v" + version, "tree": tree * 40,
            "tag_object": "a" * 40, "commit": "b" * 40,
            "stage_sha256": "c" * 64, "raw_sha256": "d" * 64}


def entry(row):
    return {"source": REPO, "sourceType": "github",
            "sourceUrl": "https://github.com/" + REPO + ".git",
            "skillPath": row["path"] + "/SKILL.md", "pinnedRef": row["ref"],
            "skillFolderHash": row["tree"], "installedAt": "2026-01-01T00:00:00Z",
            "updatedAt": "2026-01-02T00:00:00Z"}


class LockTests(unittest.TestCase):
    def setUp(self):
        self.old = pin("alpha", "0.0.1", "1")
        self.new = pin("alpha", "0.0.2", "2")
        self.add = pin("beta", "0.0.1", "3")
        self.keep = pin("gamma", "0.0.1", "4")
        self.resolution = l.encoded({"status": "RESOLVED", "repository": REPO,
            "install_authorized": False, "operation": "update", "selection": "EXPLICIT",
            "skills": [self.old], "catalog_skill_count": 1, "selected_count": 1,
            "unselected_count": 0})
        self.before = {"version": 3, "skills": {"alpha": entry(self.old),
                        "gamma": entry(self.keep), "other": {"opaque": "unchanged"}},
                       "dismissed": {"other": True}}
        self.before["skills"]["alpha"]["installedAt"] = "2025-01-01T00:00:00Z"
        self.fresh = {"version": 3, "skills": {r["id"]: entry(r)
                      for r in (self.new, self.add, self.keep)}}
        self.previous = {"version": 3, "skills": {"alpha": entry(self.old)}}
        self.contract = {"status": "BATCH_PREFLIGHT_OBSERVED", "apply_authorized": False,
            "operation": "update", "selection": "ALL", "selected_count": 3,
            "records": [
                {"schema_version": 1, "repository": REPO, "id": "alpha",
                 "operation": "update", "phase": "PREPARED", "old_version": "0.0.1",
                 "old_sha256": "e" * 64, "new_version": "0.0.2", "new_sha256": "c" * 64},
                {"schema_version": 1, "repository": REPO, "id": "beta",
                 "operation": "install", "phase": "PREPARED", "old_version": None,
                 "old_sha256": None, "new_version": "0.0.1", "new_sha256": "c" * 64}],
            "skipped": [{"id": "gamma", "version": "0.0.1", "sha256": "c" * 64}],
            "pins": [self.new, self.add, self.keep]}

    def plan(self):
        return l.plan(l.encoded(self.before), l.encoded(self.fresh),
                      l.encoded(self.previous), self.contract, self.resolution)

    def test_merge_and_selected_rollback_preserve_neighbors(self):
        after = self.plan()
        got = l.parse(after)
        self.assertEqual(got["skills"]["alpha"]["installedAt"], self.before["skills"]["alpha"]["installedAt"])
        self.assertEqual(got["skills"]["other"], self.before["skills"]["other"])
        self.assertEqual(got["skills"]["gamma"], self.before["skills"]["gamma"])
        self.assertEqual(got["dismissed"], self.before["dismissed"])
        rolled = l.parse(l.rollback_one(after, l.encoded(self.before), "alpha", self.new, self.old))
        got["skills"]["alpha"] = self.before["skills"]["alpha"]
        self.assertEqual(rolled, got)

    def test_wrong_old_pin_and_collision(self):
        self.before["skills"]["alpha"]["pinnedRef"] = "main"
        with self.assertRaisesRegex(CatalogError, "LOCK_PIN"):
            self.plan()
        self.before["skills"]["alpha"] = entry(self.old)
        self.before["skills"]["beta"] = {"opaque": True}
        with self.assertRaisesRegex(CatalogError, "LOCK_INSTALL_COLLISION"):
            self.plan()

    def test_alias_and_missing_skip(self):
        self.before["skills"]["ALPHA"] = self.before["skills"]["alpha"]
        with self.assertRaisesRegex(CatalogError, "LOCK_NAME_ALIAS"):
            self.plan()
        del self.before["skills"]["ALPHA"]
        del self.before["skills"]["gamma"]
        with self.assertRaisesRegex(CatalogError, "LOCK_PIN"):
            self.plan()

    @unittest.skipUnless(sys.platform == "linux" or sys.platform == "win32", "native no-overwrite move")
    def test_prepare_interrupt_resume_and_backup(self):
        before, after = l.encoded(self.before), self.plan()
        with tempfile.TemporaryDirectory() as folder:
            roots = [pathlib.Path(folder).resolve() / n for n in ("current", "stage", "backup", "journal")]
            for root in roots:
                root.mkdir()
            (roots[0] / l.NAME).write_bytes(before)
            self.assertEqual(l.swap(*roots, before, after, prepare=True), "LOCK_PREPARED")
            self.assertEqual((roots[0] / l.NAME).read_bytes(), before)
            real = l.move
            def interrupted(*args):
                real(*args)
                raise OSError("fixture interruption")
            with mock.patch.object(l, "move", side_effect=interrupted):
                with self.assertRaises(OSError):
                    l.swap(*roots, before, after)
            self.assertFalse((roots[0] / l.NAME).exists())
            self.assertEqual((roots[2] / l.NAME).read_bytes(), before)
            self.assertEqual(l.swap(*roots, before, after), "LOCK_APPLIED")
            self.assertEqual(l.swap(*roots, before, after), "LOCK_APPLIED")
            self.assertEqual((roots[0] / l.NAME).read_bytes(), after)
            self.assertEqual((roots[2] / l.NAME).read_bytes(), before)

    @unittest.skipUnless(sys.platform == "linux" or sys.platform == "win32", "native no-overwrite move")
    def test_absent_lock_and_conflict(self):
        after = self.plan()
        with tempfile.TemporaryDirectory() as folder:
            roots = [pathlib.Path(folder).resolve() / n for n in ("current", "stage", "backup", "journal")]
            for root in roots:
                root.mkdir()
            l.swap(*roots, None, after, prepare=True)
            (roots[0] / l.NAME).write_bytes(l.encoded(self.before))
            with self.assertRaisesRegex(CatalogError, "LOCK_LAYOUT"):
                l.swap(*roots, None, after)
            self.assertEqual((roots[0] / l.NAME).read_bytes(), l.encoded(self.before))
            (roots[0] / l.NAME).unlink()
            self.assertEqual(l.swap(*roots, None, after), "LOCK_APPLIED")
            self.assertFalse((roots[2] / l.NAME).exists())

    def test_exact_noop_keeps_lock_bytes(self):
        before = l.encoded(self.before)
        with tempfile.TemporaryDirectory() as folder:
            roots = [pathlib.Path(folder).resolve() / n for n in ("current", "stage", "backup", "journal")]
            for root in roots:
                root.mkdir()
            (roots[0] / l.NAME).write_bytes(before)
            self.assertEqual(l.swap(*roots, before, before, prepare=True), "LOCK_NOOP")
            self.assertEqual(l.swap(*roots, before, before), "LOCK_NOOP")
            self.assertEqual((roots[0] / l.NAME).read_bytes(), before)
            self.assertTrue(all(not list(root.iterdir()) for root in roots[1:]))

    def test_incomplete_receipt_is_not_overwritten(self):
        before, after = l.encoded(self.before), self.plan()
        with tempfile.TemporaryDirectory() as folder:
            roots = [pathlib.Path(folder).resolve() / n for n in ("current", "stage", "backup", "journal")]
            for root in roots:
                root.mkdir()
            (roots[0] / l.NAME).write_bytes(before)
            receipt = roots[3] / "lock-change.json"
            receipt.write_bytes(b"partial")
            with self.assertRaisesRegex(CatalogError, "LOCK_RECEIPT"):
                l.swap(*roots, before, after, prepare=True)
            self.assertEqual(receipt.read_bytes(), b"partial")
            self.assertEqual((roots[0] / l.NAME).read_bytes(), before)
            self.assertFalse((roots[1] / l.NAME).exists())
