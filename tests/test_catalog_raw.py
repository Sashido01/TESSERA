"""Exact remote Git object staging, including corrupt and unsafe inputs."""
import base64
import copy
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
from catalog_index import CatalogError, REPO, REPO_ID
from catalog_raw import prepare, prepare_history, prepare_floating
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

    def history_fixture(self):
        anchor = self.resolution["catalog_ref"]
        skill = self.resolution["skills"][0]
        commit = self.resolution["catalog_commit"]
        for ref, tag in ((anchor, self.resolution["catalog_tag_object"]),
                         (skill["ref"], skill["tag_object"])):
            self.api["git/tags/" + tag] = {"sha": tag, "tag": ref.removeprefix("refs/tags/"),
                                          "message": "fixture", "object": {"type": "commit", "sha": commit}}
        raw = b"0.0.123\n"
        blob = git_oid("blob", raw)
        self.api["git/blobs/" + blob] = {"sha": blob, "encoding": "base64",
                                         "size": len(raw), "content": base64.b64encode(raw).decode()}
        dirs, root = "1" * 40, "2" * 40
        self.api["git/commits/" + commit] = {"sha": commit, "tree": {"sha": root}}
        self.api["git/trees/" + root] = {"sha": root, "truncated": False, "tree": [
            {"path": "VERSION", "type": "blob", "mode": "100644", "sha": blob},
            {"path": "skills", "type": "tree", "mode": "040000", "sha": dirs}]}
        self.api["git/trees/" + dirs] = {"sha": dirs, "truncated": False, "tree": [
            {"path": "alpha", "type": "tree", "mode": "040000", "sha": self.tree}]}

    def history(self, get=None, **options):
        arguments = {"skill": "alpha", "skill_version": "0.0.1",
                     "anchor_version": "0.0.123", "recorded_tree": self.tree}
        arguments.update(options)
        return prepare_history(get or self.get, self.dest, **arguments)

    def test_history_exact_bytes_and_no_apply_authority(self):
        self.history_fixture()
        result = self.history()
        self.assertEqual(result["status"], "HISTORICAL_RAW_STAGE_VERIFIED")
        self.assertEqual(result["skills"][0]["tree"], self.tree)
        self.assertEqual((self.dest / "alpha/references/example.md").read_bytes(), b"fixture\n")
        self.assertFalse(result["install_authorized"])
        self.assertFalse(result["apply_authorized"])
        self.assertEqual(result["local_state"], "NOT_VERIFIED")
        self.assertNotIn("catalog_ref", result)
        self.assertEqual(result["resolver_api_calls"] + result["download_api_calls"], len(self.calls))
        self.assertFalse(any("matching-refs" in p for p in self.calls))
        import profile_plan
        import json
        with self.assertRaises(CatalogError):
            profile_plan.read_resolution(json.dumps(result).encode())

    def test_history_wrong_recorded_tree_refused_before_write(self):
        self.history_fixture()
        with self.assertRaisesRegex(CatalogError, "HISTORY_RECORDED_TREE_MISMATCH"):
            self.history(recorded_tree="f" * 40)
        self.assertFalse(self.dest.exists())

    def test_history_corrupt_raw_blob_refused_before_write(self):
        self.history_fixture()
        row = next(r for r in self.api["git/trees/" + self.tree]["tree"] if r["path"] == "SKILL.md")
        self.api["git/blobs/" + row["sha"]]["content"] = base64.b64encode(b"tampered").decode()
        with self.assertRaisesRegex(CatalogError, "RAW_BLOB_HASH"):
            self.history()
        self.assertFalse(self.dest.exists())

    def test_history_both_refs_rechecked_after_download(self):
        self.history_fixture()
        for ref in ("git/ref/tags/v0.0.123", "git/ref/tags/alpha/v0.0.1"):
            seen = 0
            def get(path):
                nonlocal seen
                result = self.get(path)
                if path == ref:
                    seen += 1
                    if seen == 3:
                        result["object"]["sha"] = "f" * 40
                return result
            with self.subTest(ref=ref), self.assertRaisesRegex(CatalogError, "RAW_REF_CHANGED"):
                self.history(get)
            self.assertFalse(self.dest.exists())

    def test_history_rejects_unsafe_tree_mode(self):
        self.history_fixture()
        row = next(r for r in self.api["git/trees/" + self.tree]["tree"] if r["path"] == "references")
        row["mode"] = "120000"
        with self.assertRaisesRegex(CatalogError, "RAW_MODE"):
            self.history()
        self.assertFalse(self.dest.exists())

    def test_history_existing_destination_preserved(self):
        self.history_fixture()
        self.dest.mkdir()
        (self.dest / "marker").write_bytes(b"keep")
        with self.assertRaises((CatalogError, FileExistsError)):
            self.history()
        self.assertEqual(list(self.dest.iterdir()), [self.dest / "marker"])
        self.assertEqual((self.dest / "marker").read_bytes(), b"keep")

    def test_normal_acquisition_rejects_historical_observation(self):
        self.history_fixture()
        from catalog_index import observe_historical_pin
        result = observe_historical_pin(self.get, skill="alpha", skill_version="0.0.1",
                                        anchor_version="0.0.123", recorded_tree=self.tree)
        with self.assertRaisesRegex(CatalogError, "PROFILE_RESOLUTION"):
            prepare(self.get, result, self.dest)
        self.assertFalse(self.dest.exists())


    def floating_fixture(self):
        self.history_fixture()
        anchor, head = self.resolution["catalog_commit"], "9" * 40
        self.api[""] = {"id": int(REPO_ID), "full_name": REPO}
        self.api["git/ref/heads/main"] = {"ref": "refs/heads/main",
                                         "object": {"type": "commit", "sha": head}}
        self.api["compare/" + anchor + "..." + head + "?per_page=1"] = {
            "status": "ahead", "ahead_by": 4, "behind_by": 0,
            "base_commit": {"sha": anchor}, "merge_base_commit": {"sha": anchor}}

    def floating(self, get=None):
        return prepare_floating(get or self.get, self.dest, skill="alpha",
                                skill_version="0.0.1", anchor_version="0.0.123",
                                recorded_tree=self.tree, observed_ref="main")

    def test_floating_acquires_exact_old_tree(self):
        self.floating_fixture()
        result = self.floating()
        self.assertEqual(result["status"], "HISTORICAL_FLOATING_RAW_STAGE_VERIFIED")
        self.assertEqual(result["skills"][0]["tree"], self.tree)
        self.assertEqual(result["skills"][0]["ref"], "main")
        self.assertEqual((self.dest / "alpha/references/example.md").read_bytes(), b"fixture\n")
        self.assertFalse(result["apply_authorized"])
        self.assertEqual(result["resolver_api_calls"] + result["download_api_calls"], len(self.calls))
        self.assertNotIn("catalog_ref", result)

    def test_floating_main_change_after_download_refused(self):
        self.floating_fixture()
        seen = 0

        def get(path):
            nonlocal seen
            got = self.get(path)
            if path == "git/ref/heads/main":
                seen += 1
                if seen == 3:
                    got["object"]["sha"] = "8" * 40
            return got

        with self.assertRaisesRegex(CatalogError, "RAW_FLOATING_MAIN_CHANGED"):
            self.floating(get)
        self.assertFalse(self.dest.exists())

    def test_floating_corrupt_blob_refused_before_write(self):
        self.floating_fixture()
        row = next(r for r in self.api["git/trees/" + self.tree]["tree"] if r["path"] == "SKILL.md")
        self.api["git/blobs/" + row["sha"]]["content"] = base64.b64encode(b"tampered").decode()
        with self.assertRaisesRegex(CatalogError, "RAW_BLOB_HASH"):
            self.floating()
        self.assertFalse(self.dest.exists())
