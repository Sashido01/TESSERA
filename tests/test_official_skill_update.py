"""Offline regression tests of the staged re-pin acceptance helper."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_official_skill_update as update


class LatestReleaseTests(unittest.TestCase):
    def responses(self, *, change=None):
        tag = "v0.1.1"
        oid, commit = "b" * 40, "a" * 40
        rows = {
            "releases/latest": {"id": 5, "tag_name": tag, "draft": False,
                                "prerelease": False, "immutable": True, "published_at": "2026-12-09T00:00:00Z"},
            "git/ref/tags/" + tag: {"ref": "refs/tags/" + tag,
                                  "object": {"type": "tag", "sha": oid}},
            "git/tags/" + oid: {"sha": oid, "tag": tag, "object": {"type": "commit", "sha": commit}},
        }
        if change:
            change(rows)
        calls = []
        def gh(*args):
            calls.append(args)
            key = args[1].removeprefix("repos/" + update.REPO + "/")
            self.assertIn(key, rows)
            return subprocess.CompletedProcess(args, 0, json.dumps(rows[key]), "")
        return gh, calls

    def test_latest_release_exact_annotated_tag(self):
        gh, calls = self.responses()
        self.assertEqual(update.latest_release(gh), (5, "refs/tags/v0.1.1", "a" * 40, "b" * 40))
        self.assertEqual(len(calls), 3)
        self.assertFalse(any("heads/main" in call[1] for call in calls))

    def test_invalid_release_never_falls_back_to_main(self):
        for key, value in (("immutable", False), ("draft", True), ("prerelease", True),
                           ("tag_name", "../main"), ("id", True), ("published_at", None)):
            gh, calls = self.responses(change=lambda rows: rows["releases/latest"].update({key: value}))
            with self.subTest(key=key), self.assertRaisesRegex(update.InstallCheckError, "UPDATE_LATEST_RELEASE_INVALID"):
                update.latest_release(gh)
            self.assertEqual(len(calls), 1)

    def test_lightweight_and_wrong_tag_target_refused(self):
        for key, row in (("git/ref/tags/v0.1.1", {"object": {"type": "commit"}}),
                         ("git/tags/" + "b" * 40, {"tag": "v0.1.2"})):
            gh, _ = self.responses(change=lambda rows: rows[key].update(row))
            with self.subTest(key=key), self.assertRaisesRegex(update.InstallCheckError, "UPDATE_LATEST_TAG"):
                update.latest_release(gh)

    def test_api_failure_no_branch_fallback(self):
        calls = []
        def gh(*args):
            calls.append(args)
            return subprocess.CompletedProcess(args, 1, "", "HTTP 403")
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_RELEASE_API_FAILED"):
            update.latest_release(gh)
        self.assertEqual(len(calls), 1)


class SwapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.target, self.staged, self.backup = (
            self.root / name for name in ("old", "staged", "backup")
        )
        for root, text in ((self.target, "old"), (self.staged, "new")):
            root.mkdir()
            (root / "SKILL.md").write_text(text, encoding="utf-8")
            (root / "scripts").mkdir()
            (root / "scripts" / "helper.py").write_text(text, encoding="utf-8")
        self.old = update.snapshot(self.target)
        self.new = update.snapshot(self.staged)

    def swap(self, **kwargs):
        update.guarded_swap(self.target, self.staged, self.backup,
                            self.old, self.new, **kwargs)

    def test_failed_apply_observation_is_file_only(self):
        self.assertEqual(update.failed_apply_observation(self.target, self.old),
                         {"scope": "DISPOSABLE_NATIVE_UPDATE_FILES_ONLY",
                          "file_snapshot": "UNCHANGED", "lock_state": "NOT_VERIFIED",
                          "rollback": "NOT_VERIFIED"})
        marker = self.target / "private-fixture"
        marker.write_bytes(b"synthetic")
        changed = update.failed_apply_observation(self.target, self.old)
        self.assertEqual(changed["file_snapshot"], "CHANGED")
        self.assertNotIn("private-fixture", json.dumps(changed))
        self.assertEqual(changed["rollback"], "NOT_VERIFIED")
        self.assertEqual(marker.read_bytes(), b"synthetic")

    def test_failed_apply_observation_missing_target_unknown(self):
        result = update.failed_apply_observation(self.root / "missing", self.old)
        self.assertEqual(result["file_snapshot"], "NOT_VERIFIED")
        self.assertEqual(result["lock_state"], "NOT_VERIFIED")

    def test_success_retains_backup(self):
        self.swap()
        self.assertEqual(update.snapshot(self.target), self.new)
        self.assertEqual(update.snapshot(self.backup), self.old)
        self.assertFalse(self.staged.exists())

    def test_rollback_injected_failure(self):
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_INJECTED_FAILURE"):
            self.swap(inject_failure=True)
        self.assertEqual(update.snapshot(self.target), self.old)
        self.assertEqual(update.snapshot(self.staged), self.new)
        self.assertFalse(self.backup.exists())

    def test_extra_hidden_file_refused_without_change(self):
        marker = self.target / ".local"
        marker.write_text("keep", encoding="utf-8")
        before = update.snapshot(self.target)
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_LOCAL_CHANGES"):
            self.swap()
        self.assertEqual(update.snapshot(self.target), before)
        self.assertFalse(self.backup.exists())

    def test_modified_file_refused(self):
        (self.target / "SKILL.md").write_text("user edit", encoding="utf-8")
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_LOCAL_CHANGES"):
            self.swap()

    def test_missing_file_refused(self):
        (self.target / "scripts" / "helper.py").unlink()
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_LOCAL_CHANGES"):
            self.swap()

    def test_empty_local_directory_refused(self):
        (self.target / "owner").mkdir()
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_LOCAL_CHANGES"):
            self.swap()

    def test_changed_stage_refused(self):
        (self.staged / "SKILL.md").write_text("tampered", encoding="utf-8")
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_STAGED_CHANGES"):
            self.swap()
        self.assertEqual(update.snapshot(self.target), self.old)

    def test_existing_backup_refused(self):
        self.backup.mkdir()
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_BACKUP_EXISTS"):
            self.swap()

    def test_restore_keeps_newer_backup(self):
        self.swap()
        later = self.root / "newer"
        update.guarded_swap(self.target, self.backup, later, self.new, self.old)
        self.assertEqual(update.snapshot(self.target), self.old)
        self.assertEqual(update.snapshot(later), self.new)

    def test_nested_backup_refused(self):
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_NESTED_PATH"):
            update.guarded_swap(self.target, self.staged, self.target / "backup",
                                self.old, self.new)

    def test_alias_refused(self):
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_PATH_ALIAS"):
            update.guarded_swap(self.target, self.target, self.backup,
                                self.old, self.old)

    def test_symlink_refused(self):
        alias = self.target / "alias"
        try:
            alias.symlink_to(self.staged / "SKILL.md")
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        with self.assertRaisesRegex(update.InstallCheckError, "UPDATE_NONREGULAR_OR_LINK"):
            update.snapshot(self.target)


if __name__ == "__main__":
    unittest.main()
