"""Cross-journal ordering checks; the live acceptance exercises real moves."""
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
from catalog_index import CatalogError
import profile_lock as lock
import profile_transaction as t


class TransactionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = pathlib.Path(temp.name).resolve()
        self.files = tuple(root / name for name in ("profile", "stage", "backup", "logs"))
        self.locks = tuple(root / name for name in ("lock", "lock-stage", "lock-backup", "lock-journal"))
        for path in self.files + self.locks:
            path.mkdir()
        self.before = lock.encoded({"version": 3, "skills": {}, "dismissed": {"old": True}})
        self.after = lock.encoded({"version": 3, "skills": {}, "dismissed": {"new": True}})
        (self.locks[0] / lock.NAME).write_bytes(self.before)

    def test_bad_lock_stops_before_file_execute(self):
        (self.locks[0] / lock.NAME).write_bytes(self.after)
        with mock.patch.object(t, "manifest"), mock.patch.object(t, "execute") as execute:
            with self.assertRaisesRegex(CatalogError, "TRANSACTION_LOCK_LAYOUT"):
                t.apply(self.files, self.locks, {}, self.before, self.after)
            execute.assert_not_called()

    def test_file_failure_preserves_current_lock(self):
        with mock.patch.object(t, "manifest"), mock.patch.object(t, "execute", side_effect=OSError("fixture")):
            with self.assertRaises(OSError):
                t.apply(self.files, self.locks, {}, self.before, self.after)
        self.assertEqual(lock.observed(self.locks[0]), self.before)
        self.assertEqual(lock.observed(self.locks[1]), self.after)
        self.assertIsNone(lock.observed(self.locks[2]))
        self.assertEqual(t.phase(self.locks, self.before, self.after), "PREPARED")

    def test_moved_lock_without_completed_files_stops(self):
        lock.swap(*self.locks, self.before, self.after, prepare=True)
        lock.move(self.locks[0], self.locks[2], self.before)
        with mock.patch.object(t, "manifest"), mock.patch.object(t, "complete", side_effect=CatalogError("incomplete")), mock.patch.object(t, "execute") as execute:
            with self.assertRaisesRegex(CatalogError, "incomplete"):
                t.apply(self.files, self.locks, {}, self.before, self.after)
            execute.assert_not_called()
        self.assertIsNone(lock.observed(self.locks[0]))
        self.assertEqual(lock.observed(self.locks[2]), self.before)

    def test_overlap_refused(self):
        with self.assertRaises(CatalogError):
            t.roots_guard(self.files, (self.files[0], *self.locks[1:]))
