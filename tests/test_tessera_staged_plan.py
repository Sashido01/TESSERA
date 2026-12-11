"""CLI staged planning: real disposable files, mocked GitHub public observations."""
import contextlib
import hashlib
import io
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import tessera as t
import catalog_index as ci
import profile_lock as lock
import profile_batch_apply
from profile_plan import Budget
from skill_tree import snapshot_raw


class StagedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name).resolve()
        self.current = self.root / "current" / ".agents"
        self.stage = self.root / "stage" / ".agents"
        self.old = self.root / "baseline" / ".agents"
        self.raw = self.root / "raw"
        self.old_raw = self.root / "old-raw"
        for p in (self.current / "skills", self.stage / "skills", self.old / "skills",
                  self.raw, self.old_raw):
            p.mkdir(parents=True)
        self.rows = [self.skill(self.raw, self.stage, n, "0.0.2", str(i))
                     for i, n in enumerate(("alpha", "beta", "gamma"), 1)]
        self.previous = [self.skill(self.old_raw, self.old, "alpha", "0.0.1", "4")]
        self.fresh = {r["id"]: self.entry(r) for r in self.rows}
        self.prior = {"alpha": self.entry(self.previous[0], installed="old")}
        self.neighbor = {"opaque": "private-fixture"}
        self.current_entries = {"neighbor": self.neighbor}
        self.refs = {"refs/tags/v0.1.1": ("a" * 40, "b" * 40),
                     "refs/tags/v0.1.0": ("c" * 40, "d" * 40),
                     **{r["ref"]: (r["tag_object"], r["commit"]) for r in self.rows + self.previous}}
        self.calls = []
        self.write_locks()

    def skill(self, raw, stage, name, ver, digit):
        folder = raw / name
        folder.mkdir()
        (folder / "VERSION").write_bytes((ver + "\n").encode())
        (folder / "SKILL.md").write_bytes(
            ("---\nname: " + name + "\ndescription: Fixture\n---\nBody\n").encode())
        (folder / ("new.txt" if ver == "0.0.2" else "old.txt")).write_bytes(b"fixture")
        dest = stage / "skills" / name
        shutil.copytree(folder, dest)
        tree = snapshot_raw(folder, Budget())[1]
        ref = "refs/tags/" + name + "/v" + ver
        (dest / "SKILL.md").write_bytes(
            ("---\nname: " + name + "\ndescription: Fixture\nmetadata:\n"
             "    github-path: skills/" + name + "\n    github-pinned: " + ref
             + "\n    github-ref: " + ref + "\n    github-repo: https://github.com/" + ci.REPO
             + "\n    github-tree-sha: " + tree + "\n---\nBody\n").encode())
        return {"id": name, "path": "skills/" + name, "version": ver, "ref": ref,
                "tree": tree, "tag_object": digit * 40, "commit": "e" * 40}

    def entry(self, row, installed="new"):
        return {"source": ci.REPO, "sourceType": "github",
                "sourceUrl": "https://github.com/" + ci.REPO + ".git",
                "skillPath": row["path"] + "/SKILL.md", "skillFolderHash": row["tree"],
                "pinnedRef": row["ref"], "installedAt": installed, "updatedAt": "new"}

    def write_locks(self):
        for root, entries in ((self.current, self.current_entries), (self.stage, self.fresh),
                              (self.old, self.prior)):
            (root / lock.NAME).write_bytes(lock.encoded({"version": 3, "skills": entries,
                                                       "dismissed": {"fixture": True}}))

    def get(self, path):
        self.calls.append(path)
        if path == "":
            return {"id": int(ci.REPO_ID), "full_name": ci.REPO}
        if path in ("releases/latest", "releases/tags/v0.1.1", "releases/tags/v0.1.0"):
            tag = "v0.1.0" if path.endswith("0.1.0") else "v0.1.1"
            return {"id": 7 if tag == "v0.1.1" else 6, "tag_name": tag, "draft": False,
                    "prerelease": False, "immutable": True, "published_at": "2026-01-01T00:00:00Z"}
        for ref, (tag, commit) in self.refs.items():
            if path == "git/ref/" + ref.removeprefix("refs/"):
                return {"ref": ref, "object": {"type": "tag", "sha": tag}}
            if path == "git/tags/" + tag:
                return {"sha": tag, "tag": ref.removeprefix("refs/tags/"), "message": "fixture",
                        "object": {"type": "commit", "sha": commit}}
        self.fail("unexpected endpoint")

    def resolve(self, get, requested, *, skills, all_skills, operation):
        source = self.rows if requested == "0.1.1" else self.previous
        rows = [r for r in source if all_skills or r["id"] in skills]
        ref = "refs/tags/v" + requested
        tag, commit = self.refs[ref]
        return {"status": "RESOLVED", "repository": ci.REPO, "operation": operation,
                "catalog_ref": ref, "catalog_tag_object": tag, "catalog_commit": commit,
                "selection": "ALL" if all_skills else "EXPLICIT",
                "catalog_skill_count": len(source), "selected_count": len(rows),
                "unselected_count": len(source)-len(rows), "skills": rows,
                "install_authorized": False}

    def plan(self, **kw):
        opts = dict(scope="codex-user", operation="update", all_skills=True)
        opts.update(kw)
        with mock.patch.object(t, "resolve", side_effect=self.resolve):
            return t.staged_preview(self.get, self.current, self.stage, self.raw, **opts)

    def mixed(self):
        shutil.copytree(self.old / "skills" / "alpha", self.current / "skills" / "alpha")
        shutil.copytree(self.stage / "skills" / "gamma", self.current / "skills" / "gamma")
        self.current_entries.update(alpha=self.prior["alpha"], gamma=self.fresh["gamma"])
        self.write_locks()
        return dict(baseline_version="0.1.0", baseline_agents_root=self.old,
                    baseline_raw=self.old_raw)

    def test_mixed_plan_exact_files_and_detached_lock(self):
        options = self.mixed()
        before = (self.current / lock.NAME).read_bytes()
        result = self.plan(**options)
        self.assertEqual(result["status"], "DRY_RUN_STAGED_PLAN_ONLY")
        rows = {r["id"]: r for r in result["actions"]}
        self.assertEqual([rows[n]["action"] for n in ("alpha", "beta", "gamma")],
                         ["UPDATE", "INSTALL", "SKIP"])
        self.assertEqual(rows["alpha"]["replacement_file_paths"],
                         ["SKILL.md", "VERSION", "new.txt", "old.txt"])
        self.assertEqual(rows["gamma"]["replacement_file_paths"], [])
        expected = {"version": 3, "skills": {**self.current_entries, **self.fresh},
                    "dismissed": {"fixture": True}}
        expected["skills"]["alpha"] = {**self.fresh["alpha"], "installedAt": "old"}
        self.assertEqual(result["desired_lock_sha256"], lock.dig(lock.encoded(expected)))
        self.assertEqual(result["review_sha256"], hashlib.sha256(t.encoded(
            {k: v for k, v in result.items() if k != "review_sha256"})).hexdigest())
        self.assertFalse(result["apply_authorized"])
        self.assertEqual(result["stage_isolation"], "NOT_VERIFIED")
        self.assertNotIn(str(self.root), json.dumps(result))
        self.assertNotIn("private-fixture", json.dumps(result))
        self.assertEqual((self.current / lock.NAME).read_bytes(), before)
        self.assertEqual((self.current / "skills" / "alpha" / "VERSION").read_bytes(), b"0.0.1\n")
        self.assertFalse((self.current / "skills" / "beta").exists())
        with self.assertRaisesRegex(ci.CatalogError, "BATCH_INPUT"):
            profile_batch_apply.manifest(result)

    def test_clean_install_absent_lock(self):
        (self.current / lock.NAME).unlink()
        result = self.plan(operation="install")
        self.assertEqual([r["action"] for r in result["actions"]], ["INSTALL"] * 3)
        self.assertIsNone(result["current_lock_sha256"])
        self.assertFalse((self.current / lock.NAME).exists())

    def test_exact_noop_preserves_original_lock_bytes(self):
        for row in self.rows:
            name = row["id"]
            shutil.copytree(self.stage / "skills" / name, self.current / "skills" / name)
        self.current_entries.update(self.fresh)
        self.write_locks()
        result = self.plan()
        self.assertEqual([r["action"] for r in result["actions"]], ["SKIP"] * 3)
        self.assertEqual(result["current_lock_sha256"], result["desired_lock_sha256"])

    def test_old_copy_requires_explicit_baseline(self):
        self.mixed()
        with self.assertRaisesRegex(ci.CatalogError, "CLI_STAGED_BASELINE_REQUIRED"):
            self.plan()

    def test_install_cannot_replace_existing_old(self):
        self.mixed()
        with self.assertRaisesRegex(ci.CatalogError, "CLI_STAGED_INSTALL_EXISTING"):
            self.plan(operation="install")

    def test_unknown_lock_blocks_before_full_file_read(self):
        options = self.mixed()
        self.current_entries["alpha"] = {**self.prior["alpha"], "pinnedRef": "unknown-fixture"}
        self.write_locks()
        with mock.patch.object(t, "preflight") as preflight:
            with self.assertRaisesRegex(ci.CatalogError, "CLI_STAGED_METADATA_BLOCKED"):
                self.plan(**options)
            preflight.assert_not_called()

    def test_target_stage_changed_blocks(self):
        (self.stage / "skills" / "alpha" / "new.txt").write_bytes(b"changed")
        with self.assertRaisesRegex(ci.CatalogError, "GH_FILE_CHANGED"):
            self.plan()

    def test_local_edit_blocks(self):
        options = self.mixed()
        (self.current / "skills" / "alpha" / "old.txt").write_bytes(b"changed")
        with self.assertRaisesRegex(ci.CatalogError, "BATCH_PLAN_BLOCKED"):
            self.plan(**options)

    def test_stage_lock_conflict_blocks(self):
        self.fresh["alpha"]["skillFolderHash"] = "0" * 40
        self.write_locks()
        with self.assertRaisesRegex(ci.CatalogError, "LOCK_PIN"):
            self.plan()

    def test_baseline_lock_conflict_blocks(self):
        options = self.mixed()
        self.prior["alpha"] = {**self.prior["alpha"], "skillFolderHash": "0" * 40}
        self.write_locks()
        with self.assertRaisesRegex(ci.CatalogError, "LOCK_PIN"):
            self.plan(**options)

    def test_late_stage_change_blocks_repeat_preflight(self):
        original = self.resolve
        calls = 0

        def changed(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                (self.stage / "skills" / "alpha" / "new.txt").write_bytes(b"changed")
            return original(*args, **kwargs)

        with mock.patch.object(t, "resolve", side_effect=changed):
            with self.assertRaisesRegex(ci.CatalogError, "GH_FILE_CHANGED"):
                t.staged_preview(self.get, self.current, self.stage, self.raw,
                                 scope="codex-user", operation="update", all_skills=True)

    def test_overlapping_roots_block_before_network(self):
        with self.assertRaisesRegex(ci.CatalogError, "PROFILE_OVERLAPPING_ROOTS"):
            t.staged_preview(self.get, self.current, self.stage, self.stage,
                             scope="codex-user", operation="update", all_skills=True)
        self.assertEqual(self.calls, [])

    def test_late_old_raw_change_blocks_after_path_inventory(self):
        options = self.mixed()
        original = t.public_inventory

        def changed(raw, *args):
            result = original(raw, *args)
            if raw == self.old_raw:
                (raw / "alpha" / "old.txt").write_bytes(b"changed")
            return result

        with mock.patch.object(t, "public_inventory", side_effect=changed):
            with self.assertRaisesRegex(ci.CatalogError, "GH_RAW_TREE_MISMATCH"):
                self.plan(**options)

    def test_late_lock_change_blocks_after_last_preflight(self):
        original = t.preflight
        calls = 0

        def changed(*args, **kwargs):
            nonlocal calls
            result = original(*args, **kwargs)
            calls += 1
            if calls == 2:
                self.fresh["alpha"]["updatedAt"] = "changed"
                (self.stage / lock.NAME).write_bytes(lock.encoded(
                    {"version": 3, "skills": self.fresh, "dismissed": {"fixture": True}}))
            return result

        with mock.patch.object(t, "preflight", side_effect=changed):
            with self.assertRaisesRegex(ci.CatalogError, "CLI_STAGED_LOCK_OR_ROOT_CHANGED"):
                self.plan()

    def test_unselected_raw_and_installed_bytes_not_read(self):
        import gh_stage
        self.fresh = {"alpha": self.fresh["alpha"]}
        self.write_locks()
        for folder in (self.raw / "beta", self.stage / "skills" / "beta",
                       self.current / "skills" / "beta"):
            folder.mkdir(exist_ok=True)
            (folder / "private.txt").write_bytes(b"private-fixture")
        with mock.patch.object(gh_stage, "snapshot_raw", wraps=gh_stage.snapshot_raw) as compare, \
                mock.patch.object(t, "snapshot_raw", wraps=t.snapshot_raw) as paths:
            result = self.plan(all_skills=False, skills=("alpha",))
        self.assertEqual([r["id"] for r in result["actions"]], ["alpha"])
        for spy in (compare, paths):
            self.assertTrue(spy.call_args_list)
            self.assertEqual({call.args[0].name for call in spy.call_args_list}, {"alpha"})
        self.assertNotIn("private.txt", json.dumps(result))

    def test_cli_partial_stage_arguments_block_before_transport(self):
        stderr = io.StringIO()
        with mock.patch.object(t, "gh_transport") as transport, contextlib.redirect_stderr(stderr):
            code = t.main(["update", "--scope", "codex-user", "--agents-root", str(self.current),
                           "--gh", str(self.root / "unused"), "--all",
                           "--stage-agents-root", str(self.stage)])
            transport.assert_not_called()
        self.assertEqual(code, 2)
        self.assertEqual(stderr.getvalue(), "BLOCKED: CLI_STAGED_INPUT\n")


if __name__ == "__main__":
    unittest.main()
