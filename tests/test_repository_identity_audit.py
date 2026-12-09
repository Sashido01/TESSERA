"""Read-only inventory of legacy owner references in every tracked file."""
import json
import pathlib
import re
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
LEGACY = re.compile(b"Sashi" + b"do01", re.IGNORECASE)


class RepositoryIdentityAudit(unittest.TestCase):
    def test_tracked_identity_inventory(self):
        raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        paths = raw.decode("utf-8").split("\0")
        paths = sorted(set(p for p in paths if p))
        self.assertTrue(paths)
        matches = {}
        for path in paths:
            candidate = ROOT / path
            self.assertTrue(candidate.is_file() and not candidate.is_symlink(), path)
            lines = candidate.read_bytes().splitlines()
            hits = [i for i, line in enumerate(lines, 1) if LEGACY.search(line)]
            if hits:
                matches[path] = hits
        print("OWNER_MIGRATION_AUDIT " + json.dumps(
            {"files": len(paths), "matched_files": len(matches), "matches": matches},
            sort_keys=True), flush=True)
