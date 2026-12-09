"""Offline release-controller negative controls and simulated state transitions."""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
import zipfile
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import release_automation as release

SHA = "a" * 40
OBJ = "b" * 40
TARGET = {"version": "0.1.0", "tag": "v0.1.0", "commit": SHA, "tag_object": OBJ,
          "controller": "c" * 40, "ci": 1, "control_ci": 2}
INTENT = {"schema_version": 2, "mode": "existing-tag", "version": "0.1.0",
          "prepare": True, "commit": SHA, "tag_object": OBJ, "ci_run_id": 1}
ASSET = b"fixture signed bytes"
NAME = "TESSERA-catalog-v0.1.0.zip"
DIGEST = hashlib.sha256(ASSET).hexdigest()
WRAPPER_BUFFER = io.BytesIO()
with zipfile.ZipFile(WRAPPER_BUFFER, "w") as z:
    z.writestr(NAME, ASSET)
WRAPPER = WRAPPER_BUFFER.getvalue()
OUTER = hashlib.sha256(WRAPPER).hexdigest()
RECEIPT = {"schema_version": 1, "repository": release.REPO, **TARGET,
           "preparation_run": 3, "signing_run": 1, "artifact_id": 2, "outer_bytes": len(WRAPPER),
           "outer_sha256": OUTER, "sha256": DIGEST, "bytes": len(ASSET),
           "notes_sha256": hashlib.sha256(b"Russian\n---\n\nEnglish").hexdigest()}


def run(path=release.CI, branch="main", event="push"):
    return {"id": 1, "head_sha": SHA, "path": path, "head_branch": branch, "event": event,
            "repository": {"full_name": release.REPO, "id": release.REPO_ID},
            "head_repository": {"full_name": release.REPO, "id": release.REPO_ID},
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
        self.assertEqual(release.parse_intent({"schema_version": 2, "mode": "current",
                                               "version": "1.0.0", "prepare": True})["mode"], "current")
        with self.assertRaises(release.Blocked):
            release.parse_intent({"schema_version": 1, "mode": "current",
                                  "version": "1.0.0", "publish": True})
        for change in ({"prepare": False}, {"prepare": 1}, {"publish": True}, {"version": "0.01.0"},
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
        for result in ({"enabled": False}, {}, release.Blocked("API_HTTP_403")):
            api_args = {"side_effect": result} if isinstance(result, Exception) else {"return_value": result}
            with patch.dict(os.environ, {}, clear=True), \
                    patch.object(release, "OWNER_CLI", Path("fixture")), \
                    patch.object(release, "verify_owner_context"), \
                    patch.object(release, "releases", return_value=None), \
                    patch.object(release, "repo_api", **api_args), \
                    patch.object(release, "gh") as gh:
                with self.assertRaises(release.Blocked):
                    release.publish(Path("unused"), TARGET, 1, owner_publish=True, approved=RECEIPT)
                gh.assert_not_called()

    def test_workflow_or_unapproved_owner_cannot_write(self):
        for env, cli, approved in (({}, None, RECEIPT), ({"GITHUB_ACTIONS": "true"}, Path("fixture"), RECEIPT),
                                   ({}, Path("fixture"), None)):
            with patch.dict(os.environ, env, clear=True), patch.object(release, "OWNER_CLI", cli), \
                    patch.object(release, "releases") as releases, patch.object(release, "gh") as gh:
                with self.assertRaisesRegex(release.Blocked, "OWNER_LOCAL_ONLY"):
                    release.publish(Path("unused"), TARGET, 1, owner_publish=True, approved=approved)
                releases.assert_not_called()
                gh.assert_not_called()

    def test_preparation_run_must_be_exact_success(self):
        value = {**run(release.PREPARER), "id": 3, "head_sha": TARGET["controller"]}
        jobs = {"total_count": 3, "jobs": [{"name": name, "status": "completed", "conclusion": "success"}
                                         for name in release.PREPARE_JOBS]}
        with patch.object(release, "repo_api", side_effect=[value, jobs]):
            release.check_preparation(RECEIPT)
        for modified in ({**value, "conclusion": "failure"}, {**value, "head_sha": SHA}):
            with patch.object(release, "repo_api", return_value=modified), self.assertRaises(release.Blocked):
                release.check_preparation(RECEIPT)
        with patch.object(release, "repo_api", side_effect=[value, {"total_count": 1, "jobs": []}]), \
                self.assertRaisesRegex(release.Blocked, "PREPARATION_JOBS"):
            release.check_preparation(RECEIPT)

    def test_receipt_rejects_bad_binding(self):
        self.assertEqual(release.receipt_schema(RECEIPT), RECEIPT)
        for change in ({"repository": "other/repo"}, {"artifact_id": True}, {"sha256": "bad"},
                       {"tag": "main"}, {"bytes": release.MAX_ARCHIVE + 1}, {"command": "ignored"}):
            with self.subTest(change=change), self.assertRaises(release.Blocked):
                release.receipt_schema({**RECEIPT, **change})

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
        row = {"id": 3, "draft": True, "prerelease": False, "assets": [
            {"id": 4, "name": NAME, "state": "uploaded", "size": len(ASSET), "digest": "sha256:" + DIGEST}]}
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
                    {"name": "tessera-catalog-v0.1.0", "id": 2, "expired": False,
                     "size_in_bytes": len(WRAPPER), "digest": "sha256:" + OUTER,
                     "workflow_run": {"id": 1, "head_sha": SHA, "head_branch": TARGET["tag"],
                                      "repository_id": release.REPO_ID, "head_repository_id": release.REPO_ID}}]}
            raise AssertionError(suffix)
        def gh(cli, *args):
            if args[0] == "api" and "GET" in args:
                if args[-1] == "repos/" + release.REPO + "/actions/artifacts/2/zip":
                    return WRAPPER
                self.assertEqual(args[-1], "repos/" + release.REPO + "/releases/assets/4")
                return ASSET
            if args[:2] == ("release", "create"):
                writes.append("draft")
                notes = Path(args[args.index("--notes-file") + 1]).read_text(encoding="utf-8")
                state["release"] = {"id": 3, "tag_name": TARGET["tag"], "draft": True,
                    "prerelease": False, "immutable": False, "name": "TESSERA 0.1.0", "body": notes,
                    "assets": [{"id": 4, "name": NAME, "state": "uploaded",
                                "size": len(ASSET), "digest": "sha256:" + DIGEST}]}
            elif args[0] == "api" and "PATCH" in args:
                self.assertIn("repos/" + release.REPO + "/releases/3", args)
                writes.append("publish")
                state["release"] = {**state["release"], "draft": False, "immutable": True}
            elif args[:2] not in (("attestation", "verify"), ("release", "verify"),
                                   ("release", "verify-asset")):
                raise AssertionError(args)
            return b""
        with patch.dict(os.environ, {}, clear=True), patch.object(release, "OWNER_CLI", Path("fixture")), \
                patch.object(release, "immutable_settings") as settings, \
                patch.object(release, "releases", side_effect=lambda tag: state["release"]), \
                patch.object(release, "repo_api", side_effect=api), \
                patch.object(release, "git", return_value=archive()), \
                patch.object(release, "package_bytes", return_value=ASSET), \
                patch.object(release, "verify"), patch.object(release, "gh", side_effect=gh), \
                patch.object(release, "verify_tag"), patch.object(release, "verify_owner_context"):
            with patch("builtins.print") as printed:
                release.publish(Path("fixture"), TARGET, 1, preparation_run=3)
                self.assertEqual(json.loads(printed.call_args.args[1]), RECEIPT)
            self.assertEqual(writes, [])
            settings.assert_not_called()
            with self.assertRaisesRegex(release.Blocked, "RECEIPT_ARTIFACT_MISMATCH"):
                release.publish(Path("fixture"), TARGET, 1, preparation_run=3, owner_publish=True,
                                approved={**RECEIPT, "artifact_id": 3})
            self.assertEqual(writes, [])
            release.publish(Path("fixture"), TARGET, 1, preparation_run=3, owner_publish=True, approved=RECEIPT)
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

    def test_owner_git_context_and_executable_fail_closed(self):
        for env in ({"GIT_DIR": "other"}, {"git_config_count": "0"}, {"GIT_CONFIG_PARAMETERS": "fixture"}):
            with patch.dict(os.environ, env, clear=True), self.assertRaisesRegex(release.Blocked, "OWNER_GIT_CONTEXT_UNSAFE"):
                release.owner_git_environment()
        with patch.dict(os.environ, {"GIT_PAGER": "cat"}, clear=True):
            release.owner_git_environment()
        with patch.object(release, "OWNER_CLI", Path("fixture")), patch.object(release, "OWNER_GIT", None):
            with self.assertRaisesRegex(release.Blocked, "OWNER_GIT_REQUIRED"):
                release.git_command("status")
            with patch.object(release, "OWNER_GIT", Path("trusted-git")):
                self.assertEqual(release.git_command("status"),
                                 ["trusted-git", "--no-pager", "--no-replace-objects", "status"])

    def test_owner_token_not_extracted_or_forwarded(self):
        with patch.dict(os.environ, {"RELEASE_SETTINGS_READ_TOKEN": "fixture",
                                     "GH_TOKEN": "job-fixture", "GITHUB_TOKEN": "job-fixture"}, clear=True):
            self.assertNotIn("RELEASE_SETTINGS_READ_TOKEN", release.child_env())
            self.assertEqual(release.child_env()["GH_TOKEN"], "job-fixture")
            with patch.object(release, "OWNER_CLI", Path("fixture")):
                self.assertNotIn("GH_TOKEN", release.child_env())
                self.assertNotIn("GITHUB_TOKEN", release.child_env())
                self.assertEqual(release.child_env()["GH_HOST"], "github.com")

    def test_workflow_scope_and_permissions(self):
        text = (ROOT / ".github/workflows/release-automation.yml").read_text(encoding="utf-8")
        self.assertIn("push:\n    branches: [main]\n    paths: ['.github/release-intent.json']", text)
        self.assertNotIn("pull_request", text)
        self.assertNotIn("workflow_run:", text)
        self.assertNotIn("continue-on-error:", text)
        self.assertNotIn("persist-credentials: true", text)
        self.assertNotIn("contents: write", text)
        self.assertEqual(text.count("actions: write"), 1)
        self.assertIn("sign:\n    needs: gate", text)
        self.assertIn("prepare:\n    needs: sign", text)
        self.assertNotIn("environment: release-publish", text)
        self.assertNotIn("secrets.", text)
        self.assertNotIn("release_automation.py publish", text)
        self.assertNotIn("release_automation.py owner", text)
        self.assertIn("release_automation.py prepare", text)
        self.assertEqual(text.count("ref: \u0024{{ github.sha }}"), 3)
