"""Offline regression for the live gh lock metadata boundary."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
from catalog_index import CatalogError, REPO
from check_official_catalog_pins import verify_lock


class CatalogLockTests(unittest.TestCase):
    def test_exact_lock_and_wrong_pin(self):
        row = {"id": "alpha", "path": "skills/alpha", "tree": "a" * 40,
               "ref": "refs/tags/alpha/v0.0.1"}
        entry = {"source": REPO, "sourceType": "github",
                 "sourceUrl": "https://github.com/" + REPO + ".git",
                 "skillPath": "skills/alpha/SKILL.md", "skillFolderHash": row["tree"],
                 "pinnedRef": row["ref"], "installedAt": "fixture", "updatedAt": "fixture"}
        with tempfile.TemporaryDirectory() as folder:
            lock = pathlib.Path(folder) / "lock.json"
            data = {"version": 3, "skills": {"alpha": entry}}
            def write():
                lock.write_text(json.dumps(data), encoding="utf-8")
            write()
            verify_lock(lock, {"skills": [row]})
            entry["pinnedRef"] = "main"
            write()
            with self.assertRaisesRegex(CatalogError, "CATALOG_LIVE_LOCK_PIN"):
                verify_lock(lock, {"skills": [row]})
            entry["pinnedRef"] = row["ref"]
            data["skills"]["other"] = entry
            write()
            with self.assertRaisesRegex(CatalogError, "CATALOG_LIVE_LOCK_SET"):
                verify_lock(lock, {"skills": [row]})
