"""Focused release-inventory tests; no network or external data."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import check_release_inventory as audit


class InventoryAuditTests(unittest.TestCase):
    def test_tree_rows(self):
        oid = "a" * 40
        row = f"100644 blob {oid}       17\tREADME.md\0".encode()
        self.assertEqual(audit.tree_rows(row), [("README.md", oid, 17)])
        with self.assertRaises(ValueError):
            audit.tree_rows(row + row)
        with self.assertRaises(ValueError):
            audit.tree_rows(row.replace(b"100644", b"120000"))
        with self.assertRaises(ValueError):
            audit.tree_rows(row[:-1])

    def test_relative_link_scope(self):
        text = "[OK](../README.md) [Bad](missing.md) [Anchor](#here) [URL](https://example.test/)\n"
        text += "\x60[code](not-a-link.md)\x60\n\x60\x60\x60\n[Example](fixture.md)\n\x60\x60\x60\n"
        self.assertEqual(audit.relative_links("docs/a.md", text, {"README.md", "docs"}),
                         ["docs/missing.md"])


if __name__ == "__main__":
    unittest.main()
