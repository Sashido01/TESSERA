"""Exact remote Git object staging, including corrupt and unsafe inputs."""
import base64
import copy
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
from catalog_index import CatalogError, REPO
from catalog_raw import prepare
from skill_tree import git_oid


class RawStageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name).resolve()
        self.dest = self.root / "raw"
        self.api = {}
        self.calls = []
        def blob(name, raw):
            sha = git_oid("blob", raw)
            self.api["git/blobs/" + sha] = {"sha": sha, "encoding": "base64",
                "size": len(raw), "content": base64.b64encode(raw).decode()}
            return {"path": name, "type": "blob", "mode": "100644", "sha": sha, "size": len(raw)}
        def tree(rows):
            wire = b"".join((b"40000" if r["type"] == "tree" else b"100644") + b" " +
                            r["path"].encode() + b"\0" + bytes.fromhex(r["sha"])
                            for r in sorted(rows, key=lambda r: r["path"] +
                                            ("/" if r["type"] == "tree" else "")))
            sha = git_oid("tree", wire)
            self.api["git/trees/" + sha] = {"sha": sha, "truncated": False, "tree": rows}
            return sha
        child = tree([blob("example.md", b"fixture\n")])
        self.tree = tree([blob("SKILL.md", b"---\nname: alpha\n---\n"),
                          blob("VERSION", b"0.0.1\n"),
                          {"path": "references", "mode": "040000", "type": "tree", "sha": child}])
        self.resolution = {"status": "RESOLVED", "repository": REPO, "operation": "update",
            "selection": "EXPLICIT", "install_authorized": False, "catalog_skill_count": 1,
            "selected_count": 1, "unselected_count": 0, "catalog_ref": "refs/tags/v0.0.123",
            "catalog_tag_object": "a" * 40, "catalog_commit": "b" * 40,
            "skills": [{"id": "alpha", "path": "skills/alpha", "version": "0.0.1",
                        "ref": "refs/tags/alpha/v0.0.1", "tag_object": "c" * 40,
                        "commit": "d" * 40, "tree": self.tree}]}
        for ref, sha in (("v0.0.123", "a" * 40), ("alpha/v0.0.1", "c" * 40)):
            self.api["git/ref/tags/" + ref] = {"ref": "refs/tags/" + ref,
                                               "object": {"type": "tag", "sha": sha}}
        self.api["git/matching-refs/tags/v"] = [{"ref": "refs/tags/v0.0.123"}]

    def get(self, path):
        self.calls.append(path)
        return copy.deepcopy(self.api[path])

    def stage(self):
        return prepare(self.get, self.resolution, self.dest, latest=True)

    def test_exact_bytes_and_no_history(self):
        result = self.stage()
        self.assertEqual(result["status"], "RAW_STAGE_VERIFIED")
        self.assertFalse(result["install_authorized"])
        self.assertEqual(result["skills"][0]["tree"], self.tree)
        self.assertEqual((self.dest / "alpha/references/example.md").read_bytes(), b"fixture\n")
        self.assertEqual(result["download_api_calls"], len(self.calls))
        self.assertTrue(all(path.startswith(("git/trees/", "git/blobs/", "git/ref/", "git/matching-refs/"))
                            for path in self.calls))

    def test_existing_destination_untouched(self):
        self.dest.mkdir()
        (self.dest / "marker").write_bytes(b"keep")
        with self.assertRaises((CatalogError, FileExistsError)):
            self.stage()
        self.assertEqual(list(self.dest.iterdir()), [self.dest / "marker"])
        self.assertEqual((self.dest / "marker").read_bytes(), b"keep")

    def test_corrupt_blob_refused_before_writing(self):
        key = next(k for k in self.api if k.startswith("git/blobs/"))
        self.api[key]["content"] = base64.b64encode(b"tampered").decode()
        with self.assertRaisesRegex(CatalogError, "RAW_BLOB_HASH"):
            self.stage()
        self.assertFalse(self.dest.exists())

    def test_unsafe_modes_and_names_refused(self):
        root = self.api["git/trees/" + self.tree]["tree"]
        original = dict(root[0])
        for name, mode in (("../outside", "100644"), ("CON.txt", "100644"),
                           ("SKILL.md", "120000"), ("SKILL.md", "100755")):
            root[0].update(path=name, mode=mode)
            with self.subTest(name=name, mode=mode), self.assertRaises(CatalogError):
                self.stage()
            self.assertFalse(self.dest.exists())
            root[0].update(original)

    def test_tree_digest_and_truncation(self):
        obj = self.api["git/trees/" + self.tree]
        obj["truncated"] = True
        with self.assertRaisesRegex(CatalogError, "RAW_TREE"):
            self.stage()
        obj["truncated"] = False
        obj["tree"][0]["path"] = "other.md"
        with self.assertRaisesRegex(CatalogError, "RAW_TREE_HASH"):
            self.stage()
        self.assertFalse(self.dest.exists())

    def test_changed_ref_and_latest_block(self):
        key = "git/ref/tags/alpha/v0.0.1"
        self.api[key]["object"]["sha"] = "e" * 40
        with self.assertRaisesRegex(CatalogError, "RAW_REF_CHANGED"):
            self.stage()
        self.api[key]["object"]["sha"] = "c" * 40
        self.api["git/matching-refs/tags/v"].append({"ref": "refs/tags/v0.0.124"})
        with self.assertRaisesRegex(CatalogError, "RAW_LATEST_CHANGED"):
            self.stage()
        self.assertFalse(self.dest.exists())
