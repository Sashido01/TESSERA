"""UP02.02 restricted frontmatter and whole-tree comparison regressions."""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import gh_stage as g
import profile_plan as p
import skill_tree as t


class GhStageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = pathlib.Path(temp.name).resolve()
        self.raw, self.stage = root / "raw", root / "stage"
        skill = self.raw / "alpha"
        skill.mkdir(parents=True)
        self.original = b"---\nname: alpha\ndescription: >-\n  First line\n  second line.\nlicense: MIT\n---\n\nBody\n"
        (skill / "SKILL.md").write_bytes(self.original)
        (skill / "VERSION").write_bytes(b"0.0.2\n")
        (skill / "data.txt").write_bytes(b"fixture")
        shutil.copytree(self.raw, self.stage)
        tree = t.snapshot_raw(skill, p.Budget())[1]
        ref = "refs/tags/alpha/v0.0.2"
        self.row = {"id": "alpha", "path": "skills/alpha", "version": "0.0.2",
                    "ref": ref, "tag_object": "a"*40, "commit": "b"*40, "tree": tree}
        self.resolution = json.dumps({"status": "RESOLVED", "repository": p.REPO,
            "install_authorized": False, "operation": "update", "selection": "EXPLICIT",
            "catalog_skill_count": 1, "selected_count": 1, "unselected_count": 0,
            "skills": [self.row]}).encode()
        self.installed = ("---\ndescription: First line second line.\nlicense: MIT\nmetadata:\n"
                          "    github-path: skills/alpha\n"
                          "    github-pinned: " + ref + "\n"
                          "    github-ref: " + ref + "\n"
                          "    github-repo: https://github.com/TalonSQU/TESSERA\n"
                          "    github-tree-sha: " + tree + "\nname: alpha\n---\nBody\n").encode()
        self.path = self.stage / "alpha" / "SKILL.md"
        self.path.write_bytes(self.installed)

    def verify(self):
        return g.verify(self.raw, self.stage, self.resolution)

    def test_exact_transformation_and_profile_digest(self):
        result = self.verify()
        _, digest = p.snapshot(self.stage / "alpha", p.inventory(self.stage / "alpha", p.Budget()), p.Budget())
        self.assertEqual(result["skills"][0]["stage_sha256"], digest)
        self.assertFalse(result["apply_authorized"])
        self.assertEqual(result["lockfile"], "NOT_VERIFIED")

    def test_repository_id_required_for_fresh_stage(self):
        with self.assertRaisesRegex(p.CatalogError, "GH_METADATA_MISMATCH"):
            g.verify(self.raw, self.stage, self.resolution, require_repo_id=True)
        self.path.write_bytes(self.installed.replace(b"metadata:\n", (
            'metadata:\n    github-repo-id: "' + g.REPO_ID + '"\n').encode()))
        self.assertEqual(g.verify(self.raw, self.stage, self.resolution,
                                  require_repo_id=True)["status"],
                         "GH_STAGE_MATCHES_SUPPLIED_RAW_TREE")
        self.verify()

    def test_wrong_repository_id_always_rejected(self):
        self.path.write_bytes(self.installed.replace(b"metadata:\n",
                                                     b'metadata:\n    github-repo-id: "1"\n'))
        with self.assertRaisesRegex(p.CatalogError, "GH_METADATA_MISMATCH"):
            self.verify()
        with self.assertRaisesRegex(p.CatalogError, "GH_METADATA_MISMATCH"):
            g.verify(self.raw, self.stage, self.resolution, require_repo_id=True)

    def test_modified_description(self):
        self.path.write_bytes(self.installed.replace(b"First line", b"Other line"))
        with self.assertRaisesRegex(p.CatalogError, "GH_HEADER_CHANGED"):
            self.verify()

    def test_wrong_ref(self):
        self.path.write_bytes(self.installed.replace(b"github-ref: refs/tags/alpha", b"github-ref: refs/tags/other"))
        with self.assertRaisesRegex(p.CatalogError, "GH_METADATA_MISMATCH"):
            self.verify()

    def test_duplicate_key(self):
        self.path.write_bytes(self.installed.replace(b"metadata:", b"name: alpha\nmetadata:"))
        with self.assertRaisesRegex(p.CatalogError, "GH_HEADER_KEY"):
            self.verify()

    def test_extra_metadata(self):
        self.path.write_bytes(self.installed.replace(b"metadata:", b"metadata:\n    local-path: other"))
        with self.assertRaisesRegex(p.CatalogError, "GH_METADATA_MISMATCH"):
            self.verify()

    def test_body_change(self):
        self.path.write_bytes(self.installed.replace(b"Body", b"Other"))
        with self.assertRaisesRegex(p.CatalogError, "GH_BODY_CHANGED"):
            self.verify()

    def test_other_file_change(self):
        (self.stage / "alpha" / "data.txt").write_bytes(b"changed")
        with self.assertRaisesRegex(p.CatalogError, "GH_FILE_CHANGED"):
            self.verify()

    def test_extra_file(self):
        (self.stage / "alpha" / "extra").write_bytes(b"x")
        with self.assertRaisesRegex(p.CatalogError, "GH_INVENTORY_MISMATCH"):
            self.verify()

    def test_raw_tree_change(self):
        (self.raw / "alpha" / "data.txt").write_bytes(b"changed")
        with self.assertRaisesRegex(p.CatalogError, "GH_RAW_TREE_MISMATCH"):
            self.verify()

    def test_unsupported_yaml_alias(self):
        self.path.write_bytes(self.installed.replace(b"license: MIT", b"license: *alias"))
        with self.assertRaisesRegex(p.CatalogError, "GH_HEADER_SCALAR"):
            self.verify()


    def historical_observation(self):
        return {"historical_anchor": {"ref": "refs/tags/v0.0.88",
                                      "tag_object": "d" * 40, "commit": self.row["commit"]},
                "skill": dict(self.row), "api_calls": 10}

    def history(self, source=g.LEGACY_REPO, **options):
        with mock.patch.object(g, "observe_historical_pin",
                               return_value=self.historical_observation()) as observe:
            result = g.verify_history(None, self.raw, self.stage, skill="alpha",
                                      skill_version="0.0.2", anchor_version="0.0.88",
                                      recorded_tree=self.row["tree"], source=source, **options)
        self.assertEqual(observe.call_count, 2)
        return result

    def legacy_header(self):
        self.path.write_bytes(self.installed.replace(g.REPO.encode(), g.LEGACY_REPO.encode()))

    def test_historical_alias_comparison_does_not_authorize_apply(self):
        self.legacy_header()
        before = self.path.read_bytes()
        result = self.history()
        self.assertEqual(result["status"], "HISTORICAL_GH_BYTES_MATCH")
        self.assertEqual(result["observed_source"], g.LEGACY_REPO)
        self.assertFalse(result["apply_authorized"])
        self.assertFalse(result["install_authorized"])
        self.assertEqual(result["lockfile"], "NOT_VERIFIED")
        self.assertEqual(result["resolver_api_calls"], 20)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertNotIn("catalog_ref", result)
        with self.assertRaisesRegex(p.CatalogError, "GH_METADATA_MISMATCH"):
            self.verify()
        with self.assertRaisesRegex(p.CatalogError, "PROFILE_RESOLUTION"):
            p.read_resolution(json.dumps(result).encode())

    def test_history_canonical_metadata(self):
        self.assertEqual(self.history(source=g.REPO)["skills"][0]["tree"], self.row["tree"])

    def test_history_blocks_other_source_and_wrong_repo_id(self):
        self.legacy_header()
        with self.assertRaisesRegex(p.CatalogError, "GH_HISTORY_SOURCE"):
            self.history(source="other/repo")
        self.path.write_bytes(self.path.read_bytes().replace(b"metadata:\n",
                                                             b'metadata:\n    github-repo-id: "1"\n'))
        with self.assertRaisesRegex(p.CatalogError, "GH_METADATA_MISMATCH"):
            self.history()

    def test_history_blocks_local_content_changes(self):
        self.legacy_header()
        (self.stage / "alpha" / "data.txt").write_bytes(b"edited")
        with self.assertRaisesRegex(p.CatalogError, "GH_FILE_CHANGED"):
            self.history()

    def test_history_blocks_extra_files_without_reading_them(self):
        self.legacy_header()
        (self.stage / "alpha" / "extra").write_bytes(b"private fixture")
        with mock.patch.object(g, "read_file", wraps=g.read_file) as read:
            with self.assertRaisesRegex(p.CatalogError, "GH_INVENTORY_MISMATCH"):
                self.history()
        read.assert_not_called()

    def test_history_never_accepts_floating_header_as_pin(self):
        self.legacy_header()
        lines = self.path.read_bytes().splitlines(keepends=True)
        self.path.write_bytes(b"".join(line.replace(self.row["ref"].encode(), b"main")
                                      for line in lines if b"github-pinned:" not in line))
        with self.assertRaisesRegex(p.CatalogError, "GH_METADATA_MISMATCH"):
            self.history()

    def test_history_ref_change_after_comparison_blocks(self):
        self.legacy_header()
        first = self.historical_observation()
        second = self.historical_observation()
        second["historical_anchor"]["tag_object"] = "e" * 40
        with mock.patch.object(g, "observe_historical_pin", side_effect=[first, second]):
            with self.assertRaisesRegex(p.CatalogError, "GH_HISTORY_REF_CHANGED"):
                g.verify_history(None, self.raw, self.stage, skill="alpha",
                                 skill_version="0.0.2", anchor_version="0.0.88",
                                 recorded_tree=self.row["tree"], source=g.LEGACY_REPO)


    def floating_header(self, ref="main"):
        lines = self.installed.splitlines(keepends=True)
        self.path.write_bytes(b"".join(line.replace(self.row["ref"].encode(), ref.encode())
                                      for line in lines if b"github-pinned:" not in line))

    def floating_observation(self, ref="main"):
        result = self.historical_observation()
        result["repository_id"] = g.REPO_ID
        result["observed_main_commit"] = "9" * 40
        result["skill"]["ref"] = ref
        result["skill"]["tag_object"] = result["historical_anchor"]["tag_object"]
        return result

    def floating(self, ref="main", source=g.REPO):
        with mock.patch.object(g, "observe_floating_main",
                               return_value=self.floating_observation(ref)):
            return g.verify_floating(None, self.raw, self.stage, skill="alpha",
                                     skill_version="0.0.2", anchor_version="0.0.88",
                                     recorded_tree=self.row["tree"], source=source,
                                     observed_ref=ref)

    def test_floating_exact_unpinned_metadata(self):
        for ref in ("main", "refs/heads/main"):
            self.floating_header(ref)
            result = self.floating(ref)
            self.assertEqual(result["status"], "HISTORICAL_FLOATING_GH_BYTES_MATCH")
            self.assertEqual(result["skills"][0]["ref"], ref)
            self.assertEqual(result["install_commit"], "NOT_VERIFIED")
            self.assertFalse(result["apply_authorized"])
            with self.assertRaisesRegex(p.CatalogError, "PROFILE_RESOLUTION"):
                p.read_resolution(json.dumps(result).encode())

    def test_floating_pinned_header_is_rejected(self):
        with self.assertRaisesRegex(p.CatalogError, "GH_METADATA_MISMATCH"):
            self.floating()

    def test_floating_wrong_repository_id_blocks(self):
        self.floating_header()
        self.path.write_bytes(self.path.read_bytes().replace(b"metadata:\n",
                                                             b'metadata:\n    github-repo-id: "1"\n'))
        with self.assertRaisesRegex(p.CatalogError, "GH_METADATA_MISMATCH"):
            self.floating()

    def test_floating_change_of_main_witness_blocks(self):
        self.floating_header()
        first, second = self.floating_observation(), self.floating_observation()
        second["observed_main_commit"] = "8" * 40
        with mock.patch.object(g, "observe_floating_main", side_effect=[first, second]):
            with self.assertRaisesRegex(p.CatalogError, "GH_FLOATING_WITNESS_CHANGED"):
                g.verify_floating(None, self.raw, self.stage, skill="alpha",
                                 skill_version="0.0.2", anchor_version="0.0.88",
                                 recorded_tree=self.row["tree"], source=g.REPO,
                                 observed_ref="main")


if __name__ == "__main__":
    unittest.main()
