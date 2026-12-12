#!/usr/bin/env python3
"""T10.03.01: real remote update and guarded re-pin acceptance.

This is a CI acceptance harness, not a user-profile updater. Destructive
upstream behavior is tested only against synthetic edits in a temporary
installation. No downloaded skill code is executed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import stat
import subprocess
import sys
import tempfile

from check_official_local_install import (
    VERSION, SKILL, fixture_env, run_command, safe_destination,
    tree_fingerprint, InstallCheckError,
)
from check_official_remote_install import (
    REPO, REF, COMMIT, TAG_OBJECT, expected_files, files_at_commit,
    require, verify_install, check_listing, MAX_FILES, MAX_BYTES, observe_core_quota,
)

from catalog_index import gh_failure_code

OLD_REF = "refs/tags/v0.0.5"
OLD_COMMIT = "b50d430b4d555380098dd7a88e7d849ff68583d1"
OLD_TAG = "652fdf798254335c753ad40df3b10561699d5147"
NEW_REF = "refs/tags/v0.0.23"
NEW_COMMIT = "90ba23df206934d90a2067019c0b38f0548ec5fc"
NEW_TAG = "e821244a623981e40e05b91894973b8e334c53a5"
SHA = re.compile(r"[0-9a-f]{40}\Z")
RELEASE_TAG = re.compile(r"v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z")


def latest_release(gh):
    """Independently resolve the exact published stable release; no main fallback."""
    def get(suffix):
        result = gh("api", "repos/" + REPO + "/" + suffix)
        require(result.returncode == 0, gh_failure_code("UPDATE_RELEASE_API_FAILED", result))
        row = json.loads(result.stdout)
        require(isinstance(row, dict), "UPDATE_RELEASE_API_INVALID")
        return row

    row = get("releases/latest")
    tag = row.get("tag_name")
    require(isinstance(tag, str) and bool(RELEASE_TAG.fullmatch(tag))
            and row.get("draft") is False and row.get("prerelease") is False
            and row.get("immutable") is True
            and type(row.get("id")) is int and row["id"] > 0
            and bool(row.get("published_at")), "UPDATE_LATEST_RELEASE_INVALID")
    ref = "refs/tags/" + tag
    remote = get("git/ref/tags/" + tag)
    obj = remote.get("object") or {}
    oid = obj.get("sha")
    require(remote.get("ref") == ref and obj.get("type") == "tag"
            and isinstance(oid, str) and bool(SHA.fullmatch(oid)), "UPDATE_LATEST_TAG_INVALID")
    annotated = get("git/tags/" + oid)
    target = annotated.get("object") or {}
    commit = target.get("sha")
    require(annotated.get("sha") == oid and annotated.get("tag") == tag
            and target.get("type") == "commit" and isinstance(commit, str)
            and bool(SHA.fullmatch(commit)), "UPDATE_LATEST_TAG_TARGET_INVALID")
    return row["id"], ref, commit, oid


def snapshot(root: pathlib.Path) -> dict[str, tuple]:
    """Include all entries, including extra files, hidden files and modes."""
    require(root.is_dir() and not root.is_symlink(), "UPDATE_DIRECTORY_INVALID")
    result = {}
    size = 0
    for p in sorted(root.rglob("*")):
        info = p.lstat()
        mode = stat.S_IMODE(info.st_mode)
        require(len(result) < MAX_FILES, "UPDATE_SNAPSHOT_LIMIT")
        if stat.S_ISDIR(info.st_mode):
            value = ("dir", mode)
        else:
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                    "UPDATE_NONREGULAR_OR_LINK")
            size += info.st_size
            require(size <= MAX_BYTES, "UPDATE_SNAPSHOT_LIMIT")
            value = ("file", mode, info.st_size, hashlib.sha256(p.read_bytes()).hexdigest())
        result[p.relative_to(root).as_posix()] = value
    require("SKILL.md" in result, "UPDATE_SKILL_MISSING")
    return result


def failed_apply_observation(target, before):
    """Bounded observation of disposable files only; not lock or rollback proof."""
    try:
        state = "UNCHANGED" if snapshot(target) == before else "CHANGED"
    except (InstallCheckError, OSError, UnicodeError, ValueError):
        state = "NOT_VERIFIED"
    return {"scope": "DISPOSABLE_NATIVE_UPDATE_FILES_ONLY", "file_snapshot": state,
            "lock_state": "NOT_VERIFIED", "rollback": "NOT_VERIFIED"}


def guarded_swap(target: pathlib.Path, staged: pathlib.Path, backup: pathlib.Path,
                 original: dict, replacement: dict, *, inject_failure=False) -> None:
    """Bounded rename/rollback test for exclusive, disposable same-volume paths.

    Not crash-atomic or safe against concurrent writers. Never deletes backup
    on rollback failure. Caller has independently verified both snapshots.
    """
    roots = (target, staged, backup)
    require(len({p.resolve() for p in roots}) == 3, "UPDATE_PATH_ALIAS")
    require(all(not p.is_symlink() for p in roots), "UPDATE_PATH_SYMLINK")
    require(all(not a.resolve().is_relative_to(b.resolve())
                for a in roots for b in roots if a != b), "UPDATE_NESTED_PATH")
    require(not backup.exists(), "UPDATE_BACKUP_EXISTS")
    require(target.parent.stat().st_dev == staged.parent.stat().st_dev ==
            backup.parent.stat().st_dev, "UPDATE_CROSS_VOLUME")
    require(snapshot(target) == original, "UPDATE_LOCAL_CHANGES")
    require(snapshot(staged) == replacement, "UPDATE_STAGED_CHANGES")
    moved_old = False
    moved_new = False
    try:
        target.rename(backup)
        moved_old = True
        if inject_failure:
            raise InstallCheckError("UPDATE_INJECTED_FAILURE")
        staged.rename(target)
        moved_new = True
        require(snapshot(target) == replacement, "UPDATE_POST_SWAP_MISMATCH")
    except Exception:
        try:
            if moved_new:
                target.rename(staged)
            if moved_old:
                backup.rename(target)
            require(snapshot(target) == original, "UPDATE_ROLLBACK_MISMATCH")
        except Exception as exc:
            raise InstallCheckError("UPDATE_ROLLBACK_FAILED_KEEP_BACKUP") from exc
        raise


def accept(repo: pathlib.Path, cli: pathlib.Path, token: str, *, observe_quota=False) -> dict[str, str]:
    require(bool(token.strip()), "UPDATE_READ_TOKEN_REQUIRED")
    repo = repo.resolve(strict=True)
    cli = cli.resolve(strict=True)
    require(cli.is_file() and os.access(cli, os.X_OK), "UPDATE_CLI_UNAVAILABLE")
    before = tree_fingerprint(repo / "skills")
    with tempfile.TemporaryDirectory(prefix="tessera-gh-update-") as folder:
        temp = pathlib.Path(folder)
        env = fixture_env(temp)
        env.update(GH_TOKEN=token, GH_TELEMETRY="off", GH_NO_EXTENSION_UPDATE_NOTIFIER="1")

        def gh(*args):
            return run_command(subprocess.run, [str(cli), *args], cwd=temp, env=env)

        v = gh("version")
        require(v.returncode == 0 and bool(re.match(
            r"^gh version " + re.escape(VERSION) + r" \(", v.stdout)),
            "UPDATE_CLI_VERSION_MISMATCH")
        if observe_quota:
            observe_core_quota(cli, temp, env, "NATIVE_UPDATE")
        old_tree, old_files = expected_files(
            repo, env, ref=OLD_REF, commit=OLD_COMMIT, tag_object=OLD_TAG)
        new_tree, new_files = expected_files(
            repo, env, ref=NEW_REF, commit=NEW_COMMIT, tag_object=NEW_TAG)
        require(old_tree != new_tree, "UPDATE_BASELINES_IDENTICAL")

        def install(name, pin, tree, files):
            dest = temp / name
            target = safe_destination(dest, SKILL)
            got = gh("skill", "install", REPO, SKILL, "--pin", pin, "--dir", str(dest))
            require(got.returncode == 0, gh_failure_code("UPDATE_BASELINE_INSTALL_FAILED", got))
            verify_install(target, files, tree, pin)
            listing = gh("skill", "list", "--dir", str(dest),
                         "--json", "skillName,sourceURL,version,pinned,path")
            require(listing.returncode == 0, "UPDATE_LIST_FAILED")
            check_listing(listing.stdout, pin, target)
            return target

        # gh v2.106.1 resolves unpinned updates to the latest release tag
        # before the default branch. The first public release changes this contract.
        selection = latest_release(gh)
        _, latest_ref, latest_sha, latest_tag = selection
        latest_tree, latest_files = expected_files(
            repo, env, ref=latest_ref, commit=latest_sha, tag_object=latest_tag)
        require(latest_tree != old_tree, "UPDATE_NO_ACTUAL_TREE_CHANGE")

        # Demonstrate actual native update behavior with fabricated local edits.
        native = install("native", OLD_REF, old_tree, old_files)
        marker = native / "owner-test-marker.txt"
        marker.write_bytes(b"synthetic owner edit; never real user data\n")
        (native / "README.md").write_bytes(b"synthetic locally modified README\n")
        native_modified = snapshot(native)
        base = ("skill", "update", SKILL, "--dir", str(native.parent))
        dry = gh(*base, "--unpin", "--dry-run")
        require(dry.returncode == 0 and "1 update(s) available" in dry.stderr
                and old_tree[:7] in dry.stdout and latest_tree[:7] in dry.stdout,
                gh_failure_code("UPDATE_NATIVE_DRY_RUN_NOT_CONFIRMED", dry))
        require(snapshot(native) == native_modified, "UPDATE_DRY_RUN_MUTATED_FILES")
        apply = gh(*base, "--unpin", "--all")
        if apply.returncode != 0 or "Updated " + SKILL not in apply.stdout:
            # Never rerun a failed mutating command; report fixed labels only.
            code = gh_failure_code("UPDATE_NATIVE_APPLY_FAILED", apply)
            print("GH_NATIVE_UPDATE_FAILURE: " + json.dumps(
                {"code": code, **failed_apply_observation(native, native_modified)},
                sort_keys=True))
            raise InstallCheckError(code)
        verify_install(native, latest_files, latest_tree, None, ref=latest_ref)
        require(not marker.exists() and (native / "README.md").read_bytes() ==
                latest_files["README.md"], "UPDATE_NATIVE_LOCAL_EDIT_RISK_NOT_CONFIRMED")
        require(latest_release(gh) == selection, "UPDATE_LATEST_RELEASE_CHANGED")

        # Safe alternative: stage an exact new pin separately and compare
        # all local entries against a known clean installed snapshot.
        current = install("current", OLD_REF, old_tree, old_files)
        staged = install("staged", NEW_REF, new_tree, new_files)
        clean, fresh = snapshot(current), snapshot(staged)
        backup = temp / "backup"
        local = current / ".owner-test-marker"
        local.write_bytes(b"keep this synthetic local file\n")
        changed = snapshot(current)
        try:
            guarded_swap(current, staged, backup, clean, fresh)
        except InstallCheckError as exc:
            require(str(exc) == "UPDATE_LOCAL_CHANGES", "UPDATE_WRONG_LOCAL_EDIT_ERROR")
        else:
            raise InstallCheckError("UPDATE_LOCAL_EDIT_NOT_REFUSED")
        require(snapshot(current) == changed and snapshot(staged) == fresh
                and not backup.exists(), "UPDATE_LOCAL_EDIT_MUTATED")
        local.unlink()
        require(snapshot(current) == clean, "UPDATE_CLEAN_BASELINE_MISMATCH")

        try:
            guarded_swap(current, staged, backup, clean, fresh, inject_failure=True)
        except InstallCheckError as exc:
            require(str(exc) == "UPDATE_INJECTED_FAILURE", "UPDATE_WRONG_FAILURE")
        else:
            raise InstallCheckError("UPDATE_INJECTED_FAILURE_NOT_RAISED")
        require(snapshot(current) == clean and snapshot(staged) == fresh
                and not backup.exists(), "UPDATE_ROLLBACK_MISMATCH")

        guarded_swap(current, staged, backup, clean, fresh)
        verify_install(current, new_files, new_tree, NEW_REF)
        require(snapshot(backup) == clean, "UPDATE_BACKUP_MISMATCH")
        # Explicit restoration of the previous pin, keeping the newer copy.
        newer_backup = temp / "newer-backup"
        guarded_swap(current, backup, newer_backup, fresh, clean)
        verify_install(current, old_files, old_tree, OLD_REF)
        require(snapshot(newer_backup) == fresh, "UPDATE_RESTORE_MISMATCH")
        require(tree_fingerprint(repo / "skills") == before, "UPDATE_SOURCE_MUTATED")
    return {"status": "PASS", "gh_version": VERSION, "old_ref": OLD_REF,
            "new_ref": NEW_REF, "old_tree": old_tree, "new_tree": new_tree,
            "native_update_release_ref": latest_ref, "native_update_release_commit": latest_sha,
            "native_update_tree": latest_tree,
            "native_unpin_dry_run": "PASS", "native_unpin_apply": "PASS",
            "native_local_edits_removed": "CONFIRMED", "local_edit_refusal": "PASS",
            "staged_repin": "PASS", "injected_rename_rollback": "PASS",
            "explicit_restore": "PASS", "crash_recovery": "NOT_VERIFIED",
            "concurrent_writers": "NOT_VERIFIED", "multi_skill_namespace": "NOT_VERIFIED",
            "user_profile_activation": "NOT_VERIFIED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=pathlib.Path, required=True)
    parser.add_argument("--cli", type=pathlib.Path, required=True)
    args = parser.parse_args()
    try:
        result = accept(args.repo, args.cli, os.environ.get("GH_TOKEN", ""),
                        observe_quota=os.environ.get("GITHUB_ACTIONS") == "true")
    except (InstallCheckError, OSError, UnicodeError, ValueError, subprocess.SubprocessError) as exc:
        print("BLOCKED: " + (str(exc) if isinstance(exc, InstallCheckError)
                             else "UPDATE_RUNTIME_FAILED"), file=sys.stderr)
        return 1
    print("GH_SKILL_UPDATE_PASS: " + json.dumps(result, sort_keys=True))
    from check_official_catalog_pins import accept as accept_catalog
    from catalog_index import CatalogError
    try:
        live = accept_catalog(args.repo, args.cli, os.environ.get("GH_TOKEN", ""),
                              observe_quota=os.environ.get("GITHUB_ACTIONS") == "true")
    except (CatalogError, InstallCheckError, OSError, UnicodeError, ValueError,
            subprocess.SubprocessError) as exc:
        code = str(exc) if isinstance(exc, (CatalogError, InstallCheckError)) else "CATALOG_LIVE_RUNTIME"
        print("BLOCKED: " + code, file=sys.stderr)
        return 1
    print("GH_CATALOG_PINS_PASS: " + json.dumps(live, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
