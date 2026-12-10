"""UP02-P01: bounded metadata observations; never authorize migration."""
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import profile_update_inspect as u
import profile_lock as lock


class UpdateInspectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name).resolve() / ".agents"
        self.profile = self.root / "skills"
        self.profile.mkdir(parents=True)
        self.names = ("alpha", "beta")
        self.resolution = json.dumps({"status": "RESOLVED", "repository": u.REPO,
            "install_authorized": False, "operation": "update", "selection": "ALL",
            "catalog_skill_count": 2, "selected_count": 2, "unselected_count": 0,
            "skills": [{"id": name, "path": "skills/" + name, "version": "0.0.2",
                        "ref": "refs/tags/" + name + "/v0.0.2", "tag_object": "a" * 40,
                        "commit": "b" * 40, "tree": "c" * 40} for name in self.names]}).encode()
        self.entries = {}

    def add(self, name, *, source=u.REPO, floating=False, version="0.0.1", tree="d" * 40,
            repo_id=None):
        folder = self.profile / name
        folder.mkdir()
        (folder / "VERSION").write_bytes((version + "\n").encode())
        ref = "main" if floating else "refs/tags/" + name + "/v" + version
        meta = {"github-repo": "https://github.com/" + source, "github-path": "skills/" + name,
                "github-ref": ref, "github-tree-sha": tree}
        if not floating:
            meta["github-pinned"] = ref
        if repo_id is not None:
            meta["github-repo-id"] = '"' + repo_id + '"'
        header = "---\nname: " + name + "\ndescription: Fixture\nmetadata:\n"
        (folder / "SKILL.md").write_bytes((header + "".join("    " + k + ": " + v + "\n"
            for k, v in meta.items()) + "---\nBody\n").encode())
        entry = {"source": source, "sourceType": "github",
                 "sourceUrl": "https://github.com/" + source + ".git",
                 "skillPath": "skills/" + name + "/SKILL.md", "skillFolderHash": tree,
                 "installedAt": "2026-01-01", "updatedAt": "2026-01-01"}
        if not floating:
            entry["pinnedRef"] = ref
        self.entries[name] = entry
        self.write_lock()
        return folder

    def write_lock(self):
        (self.root / lock.NAME).write_bytes(lock.encoded({"version": 3, "skills": self.entries}))

    def inspect(self):
        return u.inspect(self.root, self.resolution)

    def test_pinned_legacy_and_floating_metadata_not_authorized(self):
        self.add("alpha", source=u.LEGACY_REPO)
        self.add("beta", floating=True)
        report = self.inspect()
        a, b = report["decisions"]
        self.assertEqual(a["installed"]["metadata_kind"], "PINNED_METADATA")
        self.assertEqual(b["installed"]["metadata_kind"], "FLOATING_MAIN_METADATA")
        self.assertIsNone(b["installed"]["pin"])
        self.assertEqual([x["lock"] for x in (a, b)], ["METADATA_AGREES"] * 2)
        self.assertEqual([x["decision"] for x in (a, b)], ["BLOCKED"] * 2)
        self.assertFalse(report["apply_authorized"])
        self.assertEqual(a["local_changes"], "NOT_VERIFIED")

    def test_exact_metadata_is_not_skip(self):
        self.add("alpha", version="0.0.2", tree="c" * 40, repo_id=u.REPO_ID)
        self.assertEqual(self.inspect()["decisions"][0]["reason"], "EXACT_TREE_BYTES_NOT_VERIFIED")

    def test_absence_candidate_and_lock_orphan(self):
        self.assertEqual(self.inspect()["decisions"][0]["decision"], "INSTALL_CANDIDATE")
        self.entries["alpha"] = {}
        self.write_lock()
        self.assertEqual(self.inspect()["decisions"][0]["reason"], "LOCK_WITHOUT_DIRECTORY")

    def test_lock_mismatch_blocks(self):
        self.add("alpha")
        self.entries["alpha"]["skillFolderHash"] = "e" * 40
        self.write_lock()
        self.assertEqual(self.inspect()["decisions"][0]["reason"], "UPDATE_LOCK_MISMATCH")

    def test_unknown_source_not_disclosed(self):
        self.add("alpha", source="other/private")
        result = self.inspect()["decisions"][0]
        self.assertEqual(result["reason"], "UPDATE_SOURCE")
        self.assertNotIn("other/private", json.dumps(result))

    def test_wrong_repository_id_blocks(self):
        self.add("alpha", repo_id="1")
        self.assertEqual(self.inspect()["decisions"][0]["reason"], "UPDATE_REPOSITORY_ID")

    def test_downgrade_not_authorized(self):
        self.add("alpha", version="0.0.3")
        self.assertEqual(self.inspect()["decisions"][0]["reason"], "DOWNGRADE_NOT_AUTHORIZED")

    def test_does_not_read_extra_or_neighbor_files(self):
        folder = self.add("alpha")
        (folder / "private.txt").write_bytes(b"fixture")
        other = self.profile / "neighbor"
        other.mkdir()
        (other / "SKILL.md").write_bytes(b"fixture")
        before = (self.root / lock.NAME).read_bytes()
        with mock.patch.object(u, "read_file", wraps=u.read_file) as read:
            self.inspect()
        self.assertEqual({x.args[0].name for x in read.call_args_list}, {"SKILL.md", "VERSION"})
        self.assertEqual((self.root / lock.NAME).read_bytes(), before)

    def test_lock_change_during_inspection_blocks(self):
        self.add("alpha")
        before = (self.root / lock.NAME).read_bytes()
        after = lock.encoded({"version": 3, "skills": {}})
        with mock.patch.object(lock, "observed", side_effect=[before, after]):
            with self.assertRaisesRegex(u.CatalogError, "UPDATE_PROFILE_CHANGED"):
                self.inspect()

    def test_floating_with_pin_lock_conflict(self):
        self.add("alpha", floating=True)
        self.entries["alpha"]["pinnedRef"] = "main"
        self.write_lock()
        self.assertEqual(self.inspect()["decisions"][0]["reason"], "UPDATE_LOCK_MISMATCH")
