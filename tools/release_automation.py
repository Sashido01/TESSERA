#!/usr/bin/env python3
"""Explicit protected-main release intent. Never executes code from the target tag."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import posixpath
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_catalog_package import package_bytes
from verify_catalog_package import verify

REPO = "TalonSQU/TESSERA"
CI = ".github/workflows/validate.yml"
SIGNER = ".github/workflows/build-attested-catalog.yml"
INTENT = ".github/release-intent.json"
PROBE = ".github/release-settings-probe.json"
JOBS = {"catalog_checks", "history_checks", "source_secret_checks",
        "windows_skill_checks", "validate", "Создать аннотированный тег проверенной версии"}
SHA = re.compile(r"[0-9a-f]{40}\Z")
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]?)\.(0|[1-9][0-9]*)\Z")
MAX_RESPONSE = 8 * 1024 * 1024
MAX_ARCHIVE = 64 * 1024 * 1024


class Blocked(RuntimeError):
    pass


def require(condition, reason):
    if not condition:
        raise Blocked(reason)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def api(path, *, method="GET", body=None, token=None):
    require(path.startswith("repos/" + REPO + "/"), "API_SCOPE")
    token = token if token is not None else os.environ.get("GH_TOKEN", "")
    require(bool(token), "TOKEN_MISSING")
    req = Request("https://api.github.com/" + path,
                  data=json.dumps(body).encode() if body is not None else None,
                  method=method, headers={"Authorization": "Bearer " + token,
                  "Accept": "application/vnd.github+json",
                  "X-GitHub-Api-Version": "2026-03-10",
                  "Content-Type": "application/json", "User-Agent": "TESSERA-release"})
    try:
        with build_opener(NoRedirect()).open(req, timeout=30) as response:
            data = response.read(MAX_RESPONSE + 1)
            require(len(data) <= MAX_RESPONSE, "API_SIZE")
            return json.loads(data)
    except HTTPError as exc:
        raise Blocked("API_HTTP_" + str(exc.code)) from None
    except (URLError, OSError, ValueError):
        raise Blocked("API_TRANSPORT") from None


def repo_api(suffix, **kwargs):
    return api("repos/" + REPO + "/" + suffix, **kwargs)


def child_env():
    return {k: v for k, v in os.environ.items()
            if k not in {"RELEASE_SETTINGS_READ_TOKEN", "RELEASE_SETTINGS_APP_PRIVATE_KEY"}}


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True, check=True, timeout=60, env=child_env())
    require(len(result.stdout) <= MAX_ARCHIVE, "GIT_OUTPUT_LIMIT")
    return result.stdout


def git_text(*args):
    return git(*args).decode("utf-8").strip()


def parse_intent(raw):
    require(isinstance(raw, dict), "INTENT_TYPE")
    mode = raw.get("mode")
    fields = {"schema_version", "mode", "version", "publish"}
    if mode == "existing-tag":
        fields |= {"commit", "tag_object", "ci_run_id"}
    require(mode in ("existing-tag", "current") and set(raw) == fields
            and type(raw["schema_version"]) is int and raw["schema_version"] == 1
            and raw["publish"] is True
            and isinstance(raw["version"], str) and VERSION.fullmatch(raw["version"]),
            "INTENT_SCHEMA")
    if mode == "existing-tag":
        require(all(isinstance(raw[k], str) and SHA.fullmatch(raw[k])
                    for k in ("commit", "tag_object"))
                and type(raw["ci_run_id"]) is int and raw["ci_run_id"] > 0,
                "INTENT_BINDING")
    return raw


def check_run(run, sha, path, branch, event):
    require(run.get("head_sha") == sha and run.get("path") == path
            and run.get("head_branch") == branch and run.get("event") == event
            and run.get("repository", {}).get("full_name") == REPO
            and run.get("head_repository", {}).get("full_name") == REPO,
            "RUN_IDENTITY")


def check_jobs(payload):
    rows = payload.get("jobs", [])
    require(payload.get("total_count") == len(rows) == len(JOBS)
            and {x.get("name") for x in rows} == JOBS
            and all(x.get("status") == "completed" and x.get("conclusion") == "success"
                    for x in rows), "CI_REQUIRED_JOBS")


def successful_ci(run_id, sha):
    run = repo_api(f"actions/runs/{run_id}")
    check_run(run, sha, CI, "main", "push")
    require(run.get("id") == run_id, "CI_RUN_ID")
    require(run.get("status") == "completed" and run.get("conclusion") == "success",
            "CI_NOT_SUCCESS")
    check_jobs(repo_api(f"actions/runs/{run_id}/jobs?filter=latest&per_page=100"))
    return run


def main_push_context(marker):
    require(marker in (INTENT, PROBE), "CONTROLLER_MARKER")
    require(os.environ.get("GITHUB_REPOSITORY") == REPO
            and os.environ.get("GITHUB_REF") == "refs/heads/main"
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
            "CONTROLLER_CONTEXT")
    sha = os.environ.get("GITHUB_SHA", "")
    require(SHA.fullmatch(sha) and git_text("rev-parse", "HEAD") == sha,
            "CONTROLLER_SHA")
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    before = event.get("before", "")
    require(SHA.fullmatch(before) and event.get("after") == sha
            and event.get("ref") == "refs/heads/main"
            and event.get("repository", {}).get("full_name") == REPO
            and marker in git_text("diff", "--name-only", before, sha, "--", marker).splitlines(),
            "INTENT_NOT_CHANGED")
    require(repo_api("git/ref/heads/main")["object"]["sha"] == sha, "MAIN_MOVED")
    return sha, json.loads(git_text("show", sha + ":" + marker))


def control_context():
    sha, raw = main_push_context(INTENT)
    return sha, parse_intent(raw)


def parse_probe(raw):
    require(isinstance(raw, dict) and set(raw) == {"schema_version", "request_id"}
            and type(raw["schema_version"]) is int and raw["schema_version"] == 1
            and type(raw["request_id"]) is int and 0 < raw["request_id"] <= 2**31 - 1,
            "SETTINGS_PROBE_SCHEMA")
    return raw


def probe_context(*, wait=False):
    sha, raw = main_push_context(PROBE)
    request = parse_probe(raw)
    ci = find_current_ci(sha, wait=wait)
    return {"controller": sha, "control_ci": ci, "request_id": request["request_id"]}


def find_current_ci(sha, *, wait):
    deadline = time.monotonic() + (35 * 60 if wait else 0)
    while True:
        response = repo_api("actions/workflows/validate.yml/runs?event=push&branch=main&head_sha=" + sha + "&per_page=100")
        rows = response.get("workflow_runs", [])
        require(response.get("total_count") == len(rows) and len(rows) <= 1, "CI_RUN_AMBIGUOUS")
        if rows:
            run = rows[0]
            check_run(run, sha, CI, "main", "push")
            if run.get("status") == "completed":
                successful_ci(run["id"], sha)
                return run["id"]
        require(time.monotonic() < deadline, "CI_WAIT_EXPIRED")
        time.sleep(20)


def verify_tag(tag, commit, expected_object=None):
    ref = repo_api("git/ref/tags/" + tag)
    obj = ref["object"]
    require(ref.get("ref") == "refs/tags/" + tag and obj.get("type") == "tag"
            and SHA.fullmatch(obj.get("sha", "")), "TAG_NOT_ANNOTATED")
    if expected_object is not None:
        require(obj["sha"] == expected_object, "TAG_OBJECT_MOVED")
    annotation = repo_api("git/tags/" + obj["sha"])
    require(annotation.get("tag") == tag and annotation.get("sha") == obj["sha"]
            and annotation.get("object", {}).get("type") == "commit"
            and annotation["object"].get("sha") == commit
            and bool(annotation.get("message", "").strip()), "TAG_TARGET")
    require(git_text("rev-parse", "refs/tags/" + tag) == obj["sha"]
            and git_text("rev-parse", "refs/tags/" + tag + "^{commit}") == commit,
            "LOCAL_TAG_MISMATCH")
    return obj["sha"]


def target(*, wait=False):
    controller, intent = control_context()
    control_run = find_current_ci(controller, wait=wait)
    commit = intent.get("commit", controller)
    run_id = intent.get("ci_run_id", control_run)
    successful_ci(run_id, commit)
    subprocess.run(["git", "merge-base", "--is-ancestor", commit, controller],
                   check=True, capture_output=True, timeout=30, env=child_env())
    version = intent["version"]
    tag = "v" + version
    require(git_text("show", commit + ":VERSION") == version, "VERSION_MISMATCH")
    # New tags can be created after initial checkout. Fetch without credentials
    # from the ordinary public origin; never force-update an existing tag.
    subprocess.run(["git", "fetch", "--no-tags", "origin",
                    "refs/tags/" + tag + ":refs/tags/" + tag],
                   check=True, capture_output=True, timeout=60, env=child_env())
    tag_object = verify_tag(tag, commit, intent.get("tag_object"))
    return {"controller": controller, "control_ci": control_run, "version": version,
            "tag": tag, "commit": commit, "ci": run_id, "tag_object": tag_object}


def releases(tag):
    matches = []
    for page in range(1, 11):
        rows = repo_api(f"releases?per_page=100&page={page}")
        require(isinstance(rows, list) and len(rows) <= 100, "RELEASE_LIST")
        matches.extend(row for row in rows if row.get("tag_name") == tag)
        if len(rows) < 100:
            require(len(matches) <= 1, "RELEASE_COLLISION")
            return matches[0] if matches else None
    raise Blocked("RELEASE_LIST_LIMIT")


def check_signing(run, t):
    check_run(run, t["commit"], SIGNER, t["tag"], "workflow_dispatch")
    require(run.get("status") == "completed" and run.get("conclusion") == "success",
            "SIGNING_NOT_SUCCESS")


def sign(t):
    existing = releases(t["tag"])
    if existing is not None:
        # Never dispatch/build again for an already released or partial draft tag.
        require(existing.get("draft") is False and existing.get("immutable") is True
                and existing.get("prerelease") is False, "RELEASE_COLLISION")
        return 0
    previous = repo_api("actions/workflows/build-attested-catalog.yml/runs?event=workflow_dispatch&head_sha=" + t["commit"] + "&per_page=100")
    rows = previous.get("workflow_runs", [])
    require(previous.get("total_count") == len(rows), "SIGNING_RUN_LIST")
    exact = [row for row in rows if row.get("head_branch") == t["tag"]]
    require(len(exact) <= 1, "SIGNING_RUN_AMBIGUOUS")
    if exact:
        check_run(exact[0], t["commit"], SIGNER, t["tag"], "workflow_dispatch")
        run_id = exact[0]["id"]
    else:
        data = repo_api("actions/workflows/build-attested-catalog.yml/dispatches",
                        method="POST", body={"ref": t["tag"]})
        run_id = data.get("workflow_run_id")
    require(type(run_id) is int and run_id > 0, "DISPATCH_NO_RUN_ID")
    print("SIGNING_RUN_ID:", run_id, flush=True)
    deadline = time.monotonic() + 20 * 60
    while True:
        run = repo_api(f"actions/runs/{run_id}")
        check_run(run, t["commit"], SIGNER, t["tag"], "workflow_dispatch")
        require(run.get("id") == run_id, "SIGNING_RUN_ID")
        if run.get("status") == "completed":
            check_signing(run, t)
            return run_id
        require(time.monotonic() < deadline, "SIGNING_TIMEOUT")
        time.sleep(15)


def gh(cli, *args):
    result = subprocess.run([str(cli), *args], stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=180,
                            env=child_env())
    require(result.returncode == 0, "GH_" + "_".join(args[:2]).upper().replace("-", "_") + "_FAILED")
    return result.stdout


def check_secret_environment():
    env = repo_api("environments/release-publish")
    policy = env.get("deployment_branch_policy") or {}
    require(env.get("name") == "release-publish"
            and policy.get("custom_branch_policies") is True
            and policy.get("protected_branches") is False,
            "RELEASE_ENVIRONMENT_POLICY")
    rows = repo_api("environments/release-publish/deployment-branch-policies?per_page=100")
    rules = rows.get("branch_policies", [])
    require(rows.get("total_count") == len(rules) == 1
            and rules[0].get("name") == "main" and rules[0].get("type") == "branch",
            "RELEASE_ENVIRONMENT_BRANCH")


def settings_auth():
    mode = os.environ.get("RELEASE_SETTINGS_AUTH", "") or "job"
    require(mode in ("job", "app"), "SETTINGS_AUTH_MODE")
    return mode


def settings_guard():
    # Called before the pinned token action receives its environment secret.
    require(settings_auth() == "app", "SETTINGS_APP_NOT_SELECTED")
    check_secret_environment()


def immutable_settings():
    # A configured App must produce its own short-lived installation token.
    # No silent fallback to GH_TOKEN or a long-lived PAT.
    mode = settings_auth()
    secret = os.environ.get("RELEASE_SETTINGS_READ_TOKEN", "")
    if mode == "app":
        require(bool(secret) and secret != os.environ.get("GH_TOKEN"),
                "SETTINGS_APP_TOKEN_MISSING_OR_SAME")
        check_secret_environment()
        token = secret
    else:
        require(not secret, "SETTINGS_UNEXPECTED_READ_TOKEN")
        token = os.environ.get("GH_TOKEN")
    try:
        settings = repo_api("immutable-releases", token=token)
    except Blocked:
        raise Blocked("IMMUTABILITY_SETTINGS_UNVERIFIED") from None
    require(isinstance(settings, dict) and settings.get("enabled") is True, "IMMUTABILITY_NOT_ENABLED")


def settings_probe(*, wait=False, guard_only=False):
    evidence = probe_context(wait=wait)
    settings_guard()
    if not guard_only:
        immutable_settings()
        print("SETTINGS_PROBE_VERIFIED:", json.dumps({
            **evidence, "auth": "app", "immutable_enabled": True,
            "publication": "NOT_ATTEMPTED"}, sort_keys=True))
    else:
        print("SETTINGS_PROBE_GUARD:", json.dumps(evidence, sort_keys=True))


def asset_metadata(row, name, size, digest, *, draft):
    require(row.get("draft") is draft and row.get("prerelease") is False
            and (draft or row.get("immutable") is True), "RELEASE_STATE")
    assets = row.get("assets", [])
    require(len(assets) == 1 and assets[0].get("name") == name
            and assets[0].get("state") == "uploaded" and assets[0].get("size") == size
            and assets[0].get("digest") == "sha256:" + digest,
            "RELEASE_ASSET_METADATA")


def attestation(cli, path, t):
    gh(cli, "attestation", "verify", str(path), "--repo", REPO,
       "--source-ref", "refs/tags/" + t["tag"], "--source-digest", t["commit"],
       "--signer-workflow", REPO + "/" + SIGNER, "--deny-self-hosted-runners")


def download_release(cli, directory, t, name):
    directory.mkdir()
    gh(cli, "release", "download", t["tag"], "--repo", REPO,
       "--pattern", name, "--dir", str(directory))
    path = directory / name
    require(list(directory.iterdir()) == [path] and path.is_file() and not path.is_symlink()
            and 0 < path.stat().st_size <= MAX_ARCHIVE, "RELEASE_DOWNLOAD")
    return path


def verify_asset(cli, path, t, expected):
    require(path.read_bytes() == expected, "ARCHIVE_BYTES_MISMATCH")
    verify(path, version=t["version"], source_commit=t["commit"])
    attestation(cli, path, t)


def release_notes(source, t):
    stem = "RELEASE_NOTES_" + t["version"].replace(".", "_")
    parts = []
    for suffix in (".md", ".en.md"):
        path = source / "docs" / (stem + suffix)
        text = path.read_text(encoding="utf-8")
        require(bool(text.strip()), "RELEASE_NOTES")
        def absolute(match):
            target = match.group(2)
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                return match.group(0)
            relative = posixpath.normpath(posixpath.join("docs", target))
            require(not relative.startswith(("../", "/")) and (source / relative).is_file(),
                    "RELEASE_NOTES_LINK")
            return match.group(1) + "(https://github.com/" + REPO + "/blob/" + t["tag"] + "/" + relative + ")"
        parts.append(re.sub(r"(\[[^\]\n]+\])\(([^)\s]+)\)", absolute, text))
    return "\n---\n\n".join(parts)


def publish(cli, t, signing_run):
    # Inspect the published state first. An existing immutable Release is
    # verified read-only; administration access is necessary only before writes.
    existing = releases(t["tag"])
    if existing is not None:
        require(existing.get("draft") is False and existing.get("immutable") is True
                and existing.get("prerelease") is False, "EXISTING_RELEASE_BLOCKED")
    else:
        # Fail closed before any write, even draft creation.
        immutable_settings()
        require(signing_run > 0, "SIGNING_EVIDENCE_MISSING")
    name = "TESSERA-catalog-" + t["tag"] + ".zip"
    with tempfile.TemporaryDirectory(prefix="tessera-release-") as directory:
        root = Path(directory)
        source = root / "source"
        source.mkdir()
        # Read target tracked bytes only. Do not execute target scripts in a
        # publishing job. The builder/verifier are the reviewed controller.
        raw = git("archive", "--format=tar", t["commit"])
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
            require(all(member.isfile() or member.isdir() for member in archive.getmembers()),
                    "SOURCE_ARCHIVE_TYPE")
            archive.extractall(source, filter="data")
        expected = package_bytes(source, t["version"], t["commit"])
        require(0 < len(expected) <= MAX_ARCHIVE, "ARCHIVE_SIZE")
        digest = hashlib.sha256(expected).hexdigest()
        if existing is None:
            run = repo_api(f"actions/runs/{signing_run}")
            check_signing(run, t)
            require(run.get("id") == signing_run, "SIGNING_RUN_ID")
            artifacts = repo_api(f"actions/runs/{signing_run}/artifacts?per_page=100")
            rows = artifacts.get("artifacts", [])
            require(artifacts.get("total_count") == len(rows) == 1
                    and rows[0].get("name") == "tessera-catalog-" + t["tag"]
                    and rows[0].get("expired") is False
                    and type(rows[0].get("id")) is int and rows[0]["id"] > 0,
                    "SIGNING_ARTIFACT")
            staged = root / "signed"
            staged.mkdir()
            gh(cli, "run", "download", str(signing_run), "--repo", REPO,
               "--name", rows[0]["name"], "--dir", str(staged))
            path = staged / name
            require(list(staged.iterdir()) == [path] and path.is_file() and not path.is_symlink()
                    and path.stat().st_size == len(expected), "SIGNED_ARCHIVE")
            verify_asset(cli, path, t, expected)
            notes = root / "notes.md"
            notes.write_text(release_notes(source, t), encoding="utf-8")
            require(releases(t["tag"]) is None, "RELEASE_COLLISION")
            control_context()
            verify_tag(t["tag"], t["commit"], t["tag_object"])
            immutable_settings()
            gh(cli, "release", "create", t["tag"], str(path), "--repo", REPO,
               "--verify-tag", "--draft", "--title", "TESSERA " + t["version"],
               "--notes-file", str(notes))
            draft = releases(t["tag"])
            require(draft is not None, "DRAFT_MISSING")
            asset_metadata(draft, name, len(expected), digest, draft=True)
            require(draft.get("name") == "TESSERA " + t["version"]
                    and draft.get("body", "").strip() == notes.read_text(encoding="utf-8").strip(),
                    "DRAFT_NOTES_MISMATCH")
            saved = download_release(cli, root / "draft", t, name)
            verify_asset(cli, saved, t, expected)
            control_context()
            verify_tag(t["tag"], t["commit"], t["tag_object"])
            immutable_settings()
            observed = releases(t["tag"])
            require(observed is not None and observed.get("id") == draft.get("id"), "DRAFT_CHANGED")
            asset_metadata(observed, name, len(expected), digest, draft=True)
            require(observed.get("name") == draft.get("name") and observed.get("body") == draft.get("body"),
                    "DRAFT_NOTES_CHANGED")
            gh(cli, "release", "edit", t["tag"], "--repo", REPO, "--draft=false")
        # No writes to an existing release. Verify public state and bytes.
        row = releases(t["tag"])
        require(row is not None and row.get("tag_name") == t["tag"], "PUBLISHED_MISSING")
        asset_metadata(row, name, len(expected), digest, draft=False)
        if existing is not None:
            require(row.get("id") == existing.get("id"), "EXISTING_RELEASE_CHANGED")
        final = download_release(cli, root / "published", t, name)
        verify_asset(cli, final, t, expected)
        # Release attestation may appear after publication. Only read checks
        # are retried; never repeat an ambiguous publication write.
        for attempt in range(6):
            try:
                gh(cli, "release", "verify", t["tag"], "--repo", REPO)
                gh(cli, "release", "verify-asset", t["tag"], str(final), "--repo", REPO)
                break
            except Blocked:
                if attempt == 5:
                    raise
                time.sleep(10)
        verify_tag(t["tag"], t["commit"], t["tag_object"])
        print("RELEASE_VERIFIED:", json.dumps({"tag": t["tag"], "commit": t["commit"],
              "tag_object": t["tag_object"], "ci": t["ci"], "controller": t["controller"],
              "signing_run": signing_run, "release_id": row["id"], "asset_id": row["assets"][0]["id"],
              "sha256": digest, "bytes": len(expected), "immutable": True}, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("gate", "sign", "publish", "settings-guard",
                                         "probe-guard", "probe-settings"))
    parser.add_argument("--cli", type=Path)
    parser.add_argument("--signing-run", type=int, default=-1)
    args = parser.parse_args()
    try:
        if args.phase in ("probe-guard", "probe-settings"):
            settings_probe(wait=args.phase == "probe-guard", guard_only=args.phase == "probe-guard")
            return 0
        t = target(wait=args.phase == "gate")
        print("RELEASE_TARGET:", json.dumps(t, sort_keys=True), flush=True)
        if args.phase == "settings-guard":
            settings_guard()
        elif args.phase == "sign":
            run_id = sign(t)
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
                out.write(f"run_id={run_id}\n")
        elif args.phase == "publish":
            require(args.cli is not None and args.cli.is_absolute()
                    and args.cli.is_file() and args.signing_run >= 0, "PUBLISH_ARGS")
            publish(args.cli, t, args.signing_run)
    except Blocked as exc:
        print("BLOCKED: " + str(exc), file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, RuntimeError,
            subprocess.SubprocessError, tarfile.TarError):
        print("BLOCKED: RELEASE_RUNTIME_OR_EVIDENCE_INVALID", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
