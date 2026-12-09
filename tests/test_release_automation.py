"""Offline release-controller negative controls and simulated state transitions."""
from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import release_automation as release

SHA = "a" * 40
OBJ = "b" * 40
TARGET = {"version": "0.1.0", "tag": "v0.1.0", "commit": SHA, "tag_object": OBJ,
          "controller": "c" * 40, "ci": 1, "control_ci": 2}
INTENT = {"schema_version": 1, "mode": "existing-tag", "version": "0.1.0",
          "publish": True, "commit": SHA, "tag_object": OBJ, "ci_run_id": 1}
ASSET = b"fixture signed bytes"
NAME = "TESSERA-catalog-v0.1.0.zip"
DIGEST = hashlib.sha256(ASSET).hexdigest()


def run(path=release.CI, branch="main", event="push"):
    return {"id": 1, "head_sha": SHA, "path": path, "head_branch": branch, "event": event,
            "repository": {"full_name": release.REPO}, "head_repository": {"full_name": release.REPO},
            "status": "completed", "conclusion": "success"}


def archive():
    result = io.BytesIO()
    with tarfile.open(fileobj=result, mode="w") as tar:
        for path, data in {"docs/RELEASE_NOTES_0_1_0.md": b"Russian",
                           "docs/RELEASE_NOTES_0_1_0.en.md": b"English"}.items():
            info = tarfile.TarInfo(path)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return result.getvalue()


class ReleaseAutomationTests(unittest.TestCase):
    def test_explicit_intent_schema(self):
        self.assertEqual(release.parse_intent(INTENT), INTENT)
        self.assertEqual(release.parse_intent({"schema_version": 1, "mode": "current",
                                               "version": "1.0.0", "publish": True})["mode"], "current")
        for change in ({"publish": False}, {"publish": 1}, {"version": "0.01.0"},
                       {"version": "0.1.0;echo bad"}, {"commit": "main"}, {"ci_run_id": True},
                       {"command": "ignored"}, {"tag_object": "b"}):
            with self.subTest(change=change), self.assertRaises(release.Blocked):
                release.parse_intent({**INTENT, **change})

    def test_run_identity_and_exact_jobs(self):
        value = run()
        release.check_run(value, SHA, release.CI, "main", "push")
        for field, invalid in (("head_sha", OBJ), ("path", release.SIGNER),
                               ("event", "pull_request"), ("head_branch", "feature"),
                               ("head_repository", {"full_name": "other/repo"})):
            with self.subTest(field=field), self.assertRaises(release.Blocked):
                release.check_run({**value, field: invalid}, SHA, release.CI, "main", "push")
        jobs = [{"name": name, "status": "completed", "conclusion": "success"} for name in release.JOBS]
        release.check_jobs({"jobs": jobs, "total_count": len(jobs)})
        with self.assertRaises(release.Blocked):
            release.check_jobs({"jobs": jobs[:-1], "total_count": len(jobs)-1})
        jobs[0]["conclusion"] = "skipped"
        with self.assertRaises(release.Blocked):
            release.check_jobs({"jobs": jobs, "total_count": len(jobs)})

    def test_unsuccessful_ci_blocked(self):
        with patch.object(release, "repo_api", return_value={**run(), "conclusion": "failure"}):
            with self.assertRaisesRegex(release.Blocked, "CI_NOT_SUCCESS"):
                release.successful_ci(1, SHA)

    def test_tag_identity(self):
        ref = {"ref": "refs/tags/v0.1.0", "object": {"type": "tag", "sha": OBJ}}
        tag = {"tag": "v0.1.0", "sha": OBJ, "message": "fixture",
               "object": {"type": "commit", "sha": SHA}}
        with patch.object(release, "repo_api", side_effect=[ref, tag]), \
                patch.object(release, "git_text", side_effect=[OBJ, SHA]):
            self.assertEqual(release.verify_tag("v0.1.0", SHA, OBJ), OBJ)
        with patch.object(release, "repo_api", return_value={**ref, "object": {"type": "commit", "sha": SHA}}):
            with self.assertRaisesRegex(release.Blocked, "TAG_NOT_ANNOTATED"):
                release.verify_tag("v0.1.0", SHA, OBJ)

    def test_immutable_fail_closed_before_writes(self):
        for result in ({"enabled": False}, {}):
            with patch.object(release, "releases", return_value=None), \
                    patch.object(release, "repo_api", return_value=result), \
                    patch.dict(os.environ, {"GH_TOKEN": "fixture"}), \
                    patch.object(release, "gh") as gh:
                with self.assertRaises(release.Blocked):
                    release.publish(Path("unused"), TARGET, 1)
                gh.assert_not_called()
        with patch.object(release, "releases", return_value=None), \
                patch.object(release, "repo_api", side_effect=release.Blocked("API_HTTP_403")), \
                patch.object(release, "gh") as gh:
            with self.assertRaisesRegex(release.Blocked, "IMMUTABILITY_SETTINGS_UNVERIFIED"):
                release.publish(Path("unused"), TARGET, 1)
            gh.assert_not_called()

    def test_draft_collision_never_written(self):
        for row in ({"draft": True}, {"draft": False, "prerelease": False, "immutable": False},
                    {"draft": False, "prerelease": True, "immutable": True}):
            with self.subTest(row=row), patch.object(release, "immutable_settings") as settings, \
                    patch.object(release, "releases", return_value=row), \
                    patch.object(release, "gh") as gh:
                with self.assertRaisesRegex(release.Blocked, "EXISTING_RELEASE_BLOCKED"):
                    release.publish(Path("unused"), TARGET, 1)
                settings.assert_not_called()
                gh.assert_not_called()

    def test_wrong_signer_and_artifact_metadata(self):
        with self.assertRaises(release.Blocked):
            release.check_signing(run(), TARGET)
        row = {"draft": True, "prerelease": False, "assets": [
            {"name": NAME, "state": "uploaded", "size": len(ASSET), "digest": "sha256:" + DIGEST}]}
        release.asset_metadata(row, NAME, len(ASSET), DIGEST, draft=True)
        for key, value in (("digest", "sha256:" + "0"*64), ("size", 0), ("name", "other.zip")):
            invalid = {**row, "assets": [{**row["assets"][0], key: value}]}
            with self.subTest(key=key), self.assertRaises(release.Blocked):
                release.asset_metadata(invalid, NAME, len(ASSET), DIGEST, draft=True)

    def test_simulated_publication_and_idempotent_verify(self):
        state = {"release": None}
        writes = []
        def api(suffix, **kwargs):
            if suffix == "actions/runs/1":
                return run(release.SIGNER, TARGET["tag"], "workflow_dispatch")
            if suffix == "actions/runs/1/artifacts?per_page=100":
                return {"total_count": 1, "artifacts": [
                    {"name": "tessera-catalog-v0.1.0", "id": 2, "expired": False}]}
            raise AssertionError(suffix)
        def gh(cli, *args):
            if args[:2] == ("run", "download") or args[:2] == ("release", "download"):
                dest = Path(args[args.index("--dir") + 1])
                (dest / NAME).write_bytes(ASSET)
            elif args[:2] == ("release", "create"):
                writes.append("draft")
                notes = Path(args[args.index("--notes-file") + 1]).read_text(encoding="utf-8")
                state["release"] = {"id": 3, "tag_name": TARGET["tag"], "draft": True,
                    "prerelease": False, "immutable": False, "name": "TESSERA 0.1.0", "body": notes,
                    "assets": [{"id": 4, "name": NAME, "state": "uploaded",
                                "size": len(ASSET), "digest": "sha256:" + DIGEST}]}
            elif args[:2] == ("release", "edit"):
                writes.append("publish")
                state["release"] = {**state["release"], "draft": False, "immutable": True}
            elif args[:2] not in (("attestation", "verify"), ("release", "verify"),
                                   ("release", "verify-asset")):
                raise AssertionError(args)
            return b""
        with patch.object(release, "immutable_settings"), \
                patch.object(release, "releases", side_effect=lambda tag: state["release"]), \
                patch.object(release, "repo_api", side_effect=api), \
                patch.object(release, "git", return_value=archive()), \
                patch.object(release, "package_bytes", return_value=ASSET), \
                patch.object(release, "verify"), patch.object(release, "gh", side_effect=gh), \
                patch.object(release, "verify_tag"), patch.object(release, "control_context"):
            release.publish(Path("fixture"), TARGET, 1)
            self.assertEqual(writes, ["draft", "publish"])
            with patch.object(release, "immutable_settings", side_effect=AssertionError("admin API must not be used for existing immutable release")) as settings:
                release.publish(Path("fixture"), TARGET, 0)
                settings.assert_not_called()
            self.assertEqual(writes, ["draft", "publish"])

    def test_release_list_unavailable_blocks_without_writes(self):
        with patch.object(release, "releases", side_effect=release.Blocked("API_HTTP_403")), \
                patch.object(release, "immutable_settings") as settings, \
                patch.object(release, "gh") as gh:
            with self.assertRaisesRegex(release.Blocked, "API_HTTP_403"):
                release.publish(Path("unused"), TARGET, 1)
            settings.assert_not_called()
            gh.assert_not_called()

    def test_secret_requires_only_main_environment(self):
        env = {"name": "release-publish", "deployment_branch_policy":
               {"custom_branch_policies": True, "protected_branches": False}}
        rows = {"total_count": 1, "branch_policies": [{"name": "main", "type": "branch"}]}
        with patch.object(release, "repo_api", side_effect=[env, rows]):
            release.check_secret_environment()
        for rule in ({"name": "*", "type": "branch"}, {"name": "main", "type": "tag"},
                     {"name": "main"}):
            with patch.object(release, "repo_api", side_effect=[env,
                    {"total_count": 1, "branch_policies": [rule]}]), \
                    self.assertRaisesRegex(release.Blocked, "RELEASE_ENVIRONMENT_BRANCH"):
                release.check_secret_environment()
        with patch.object(release, "repo_api", return_value={"name": "release-publish"}), \
                self.assertRaisesRegex(release.Blocked, "RELEASE_ENVIRONMENT_POLICY"):
            release.check_secret_environment()

    def test_app_read_token_explicit_and_never_used_for_other_calls(self):
        env = {"RELEASE_SETTINGS_AUTH": "app", "RELEASE_SETTINGS_READ_TOKEN": "fixture-app",
               "GH_TOKEN": "fixture-job"}
        with patch.dict(os.environ, env, clear=True), \
                patch.object(release, "check_secret_environment") as guard, \
                patch.object(release, "repo_api", return_value={"enabled": True}) as api:
            release.immutable_settings()
            guard.assert_called_once_with()
            api.assert_called_once_with("immutable-releases", token="fixture-app")
            self.assertEqual(release.child_env()["GH_TOKEN"], "fixture-job")
            self.assertNotIn("RELEASE_SETTINGS_READ_TOKEN", release.child_env())

    def test_app_mode_never_falls_back_to_job_token(self):
        for token in ("", "fixture-job"):
            with patch.dict(os.environ, {"RELEASE_SETTINGS_AUTH": "app",
                    "RELEASE_SETTINGS_READ_TOKEN": token, "GH_TOKEN": "fixture-job"}, clear=True), \
                    patch.object(release, "repo_api") as api:
                with self.assertRaisesRegex(release.Blocked, "SETTINGS_APP_TOKEN_MISSING_OR_SAME"):
                    release.immutable_settings()
                api.assert_not_called()
        with patch.dict(os.environ, {"RELEASE_SETTINGS_AUTH": "legacy"}, clear=True), \
                patch.object(release, "repo_api") as api:
            with self.assertRaisesRegex(release.Blocked, "SETTINGS_AUTH_MODE"):
                release.immutable_settings()
            api.assert_not_called()

    def test_job_mode_rejects_unexpected_extra_token(self):
        with patch.dict(os.environ, {"RELEASE_SETTINGS_READ_TOKEN": "unexpected",
                                     "GH_TOKEN": "job-fixture"}, clear=True), \
                patch.object(release, "repo_api") as api:
            with self.assertRaisesRegex(release.Blocked, "SETTINGS_UNEXPECTED_READ_TOKEN"):
                release.immutable_settings()
            api.assert_not_called()

    def test_app_guard_blocks_before_minting_when_policy_bad(self):
        with patch.dict(os.environ, {"RELEASE_SETTINGS_AUTH": "app"}, clear=True), \
                patch.object(release, "check_secret_environment", side_effect=release.Blocked("RELEASE_ENVIRONMENT_POLICY")), \
                patch.object(release, "repo_api") as api:
            with self.assertRaisesRegex(release.Blocked, "RELEASE_ENVIRONMENT_POLICY"):
                release.settings_guard()
            api.assert_not_called()
        with patch.dict(os.environ, {}, clear=True), patch.object(release, "check_secret_environment") as guard:
            with self.assertRaisesRegex(release.Blocked, "SETTINGS_APP_NOT_SELECTED"):
                release.settings_guard()
            guard.assert_not_called()

    def test_probe_request_is_read_only_and_strict(self):
        value = {"schema_version": 1, "request_id": 1}
        self.assertEqual(release.parse_probe(value), value)
        for change in ({"schema_version": True}, {"request_id": True}, {"request_id": 0},
                       {"publish": True}, {"command": "ignored"}):
            with self.subTest(change=change), self.assertRaises(release.Blocked):
                release.parse_probe({**value, **change})
        evidence = {"controller": SHA, "control_ci": 1, "request_id": 1}
        with patch.object(release, "probe_context", return_value=evidence), \
                patch.object(release, "settings_guard"), patch.object(release, "immutable_settings") as settings, \
                patch.object(release, "publish") as publish, patch.object(release, "sign") as sign, \
                patch.object(release, "gh") as gh:
            release.settings_probe(guard_only=True)
            settings.assert_not_called()
            release.settings_probe()
            settings.assert_called_once_with()
            publish.assert_not_called()
            sign.assert_not_called()
            gh.assert_not_called()

    def test_settings_secret_not_forwarded_to_subprocesses(self):
        with patch.dict(os.environ, {"RELEASE_SETTINGS_READ_TOKEN": "fixture", "GH_TOKEN": "job-fixture"}):
            self.assertNotIn("RELEASE_SETTINGS_READ_TOKEN", release.child_env())
            self.assertEqual(release.child_env()["GH_TOKEN"], "job-fixture")

    def test_workflow_scope_and_permissions(self):
        text = (ROOT / ".github/workflows/release-automation.yml").read_text(encoding="utf-8")
        self.assertIn("push:\n    branches: [main]\n    paths: ['.github/release-intent.json']", text)
        self.assertNotIn("pull_request", text)
        self.assertNotIn("workflow_run:", text)
        self.assertNotIn("continue-on-error:", text)
        self.assertNotIn("persist-credentials: true", text)
        self.assertEqual(text.count("contents: write"), 1)
        self.assertEqual(text.count("actions: write"), 1)
        self.assertIn("sign:\n    needs: gate", text)
        self.assertIn("publish:\n    needs: sign\n    environment: release-publish", text)
        self.assertEqual(text.count("RELEASE_SETTINGS_READ_TOKEN"), 1)
        self.assertNotIn("secrets.RELEASE_SETTINGS_READ_TOKEN", text)
        self.assertIn("needs.sign.outputs.run_id != '0' && vars.RELEASE_SETTINGS_AUTH == 'app'", text)
        self.assertLess(text.index("release_automation.py settings-guard"),
                        text.index("actions/create-github-app-token@"))
        self.assertIn("permission-administration: read", text)
        self.assertIn("repositories: TESSERA", text)
        self.assertIn("skip-token-revoke: false", text)
        self.assertIn("actions/create-github-app-token@f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc", text)
        self.assertEqual(text.count("ref: \u0024{{ github.sha }}"), 3)

    def test_settings_probe_workflow_no_release_write_or_deployment(self):
        text = (ROOT / ".github/workflows/release-settings-probe.yml").read_text(encoding="utf-8")
        self.assertIn("push:\n    branches: [main]\n    paths: ['.github/release-settings-probe.json']", text)
        self.assertIn("name: release-publish\n      deployment: false", text)
        self.assertNotIn("pull_request", text)
        self.assertNotIn("workflow_dispatch", text)
        self.assertNotIn(": write", text)
        self.assertNotIn("release-intent.json", text)
        self.assertNotIn("persist-credentials: true", text)
        self.assertNotIn("release_automation.py publish", text)
        self.assertLess(text.index("release_automation.py probe-guard"),
                        text.index("actions/create-github-app-token@"))
        self.assertLess(text.index("actions/create-github-app-token@"),
                        text.index("release_automation.py probe-settings"))
        self.assertIn("permission-administration: read", text)
        self.assertIn("repositories: TESSERA", text)
        self.assertIn("skip-token-revoke: false", text)
        self.assertIn("actions/create-github-app-token@f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc", text)
