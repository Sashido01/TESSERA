#!/usr/bin/env python3
"""UP02-P03: bounded, read-only Codex user-scope CLI preview.

No skill install, staging, apply, profile creation, or release publication.
Invoke only from an independently trusted exact source checkout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys

from catalog_index import (CatalogError, GitObservation, REPO, gh_transport,
                           require, resolve, selection, verify_repository, version)
from profile_plan import identity, metadata, ordinary_root, read_resolution
from profile_update_inspect import inspect


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
            + "\n").encode("utf-8")


def release_info(get, requested):
    """Observe GitHub Release metadata, not asset digest or attestation."""
    if requested is not None:
        version(requested)
    endpoint = "releases/latest" if requested is None else "releases/tags/v" + requested
    obj = get(endpoint)
    require(isinstance(obj, dict) and type(obj.get("id")) is int and obj["id"] > 0
            and obj.get("draft") is False and obj.get("prerelease") is False
            and obj.get("immutable") is True
            and isinstance(obj.get("tag_name"), str) and obj["tag_name"].startswith("v")
            and isinstance(obj.get("published_at"), str)
            and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",
                             obj["published_at"]), "CLI_RELEASE_METADATA")
    tag = obj["tag_name"]
    version(tag[1:])
    require(requested is None or tag == "v" + requested, "CLI_RELEASE_TAG")
    return {"id": obj["id"], "tag": tag, "published_at": obj["published_at"]}


def preview(get, agents_root, *, scope, operation, skills=(), all_skills=False,
            catalog_version=None):
    """Use actual resolver + metadata inspector; never infer verified local bytes."""
    require(scope == "codex-user" and operation in ("install", "update"), "CLI_SCOPE")
    names = selection(skills, all_skills)
    if catalog_version is not None:
        version(catalog_version)
    root = ordinary_root(agents_root)
    require(root.name == ".agents", "CLI_SCOPE")
    profile = ordinary_root(root / "skills")
    ids = [identity(metadata(p)) for p in (root, profile)]
    bounded = GitObservation(get).fresh
    repo_id = verify_repository(bounded)
    release = release_info(bounded, catalog_version)
    target = resolve(bounded, release["tag"][1:], skills=skills, all_skills=all_skills,
                     operation=operation)
    raw = encoded(target)
    target = read_resolution(raw)
    require(target["operation"] == operation and
            target["catalog_ref"] == "refs/tags/" + release["tag"]
            and target["selection"] == ("ALL" if all_skills else "EXPLICIT")
            and (all_skills or {r["id"] for r in target["skills"]} == names),
            "CLI_TARGET_SELECTION")
    before = inspect(root, raw, allow_install=operation == "install")
    # Reobserve the exact released tag and independent pins after profile reads.
    observer = GitObservation(bounded)
    require(observer.annotated(target["catalog_ref"]) ==
            (target["catalog_tag_object"], target["catalog_commit"]), "CLI_TARGET_CHANGED")
    for row in target["skills"]:
        require(observer.annotated(row["ref"]) == (row["tag_object"], row["commit"]),
                "CLI_TARGET_CHANGED")
    observer.recheck()
    require(release_info(bounded, catalog_version) == release
            and verify_repository(bounded) == repo_id, "CLI_RELEASE_CHANGED")
    require(inspect(root, raw, allow_install=operation == "install") == before
            and [identity(metadata(ordinary_root(p))) for p in (root, profile)] == ids,
            "CLI_PROFILE_CHANGED")
    decisions = []
    for row in before["decisions"]:
        # Existing metadata alone never establishes SKIP, UPDATE, or INSTALL.
        result = dict(row)
        if operation == "install" and row.get("installed") is not None:
            result["operation_guard"] = "EXISTING_COPY_NO_REPLACEMENT"
        decisions.append(result)
    report = {"schema_version": 1, "status": "DRY_RUN_METADATA_ONLY",
              "scope": scope, "operation": operation, "repository": REPO,
              "repository_id": repo_id, "release": release,
              "release_metadata": "IMMUTABLE_REOBSERVED",
              "release_asset_attestation": "NOT_VERIFIED",
              "catalog_ref": target["catalog_ref"], "catalog_commit": target["catalog_commit"],
              "catalog_tag_object": target["catalog_tag_object"], "pins": target["skills"],
              "selection": target["selection"], "selected_count": target["selected_count"],
              "unselected_count": target["unselected_count"], "decisions": decisions,
              "lock_sha256": before["lock_sha256"],
              "profile_scope_sha256": hashlib.sha256(encoded([str(root), ids])).hexdigest(),
              "decision": "BLOCKED", "reason": "VERIFIED_STAGING_AND_APPLY_NOT_IMPLEMENTED",
              "apply_authorized": False, "local_bytes": "NOT_VERIFIED",
              "affected_files": "NOT_VERIFIED", "exclusive_access": "NOT_VERIFIED",
              "desktop_discovery": "NOT_VERIFIED", "snapshot_atomic": False}
    return {**report, "observation_sha256": hashlib.sha256(encoded(report)).hexdigest()}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # Do not echo arbitrary arguments or local paths in diagnostics.
        self.exit(2, "BLOCKED: CLI_ARGUMENTS\n")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("operation", choices=("install", "update"))
    parser.add_argument("--scope", required=True, choices=("codex-user",))
    parser.add_argument("--agents-root", type=pathlib.Path, required=True)
    parser.add_argument("--gh", type=pathlib.Path, required=True)
    parser.add_argument("--version", help="Exact published immutable catalog version; default latest Release")
    select = parser.add_mutually_exclusive_group(required=True)
    select.add_argument("--all", action="store_true")
    select.add_argument("--skill", action="append", default=[])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true", help="Not implemented; fails before I/O")
    args = parser.parse_args(argv)
    try:
        require(not args.apply, "CLI_APPLY_NOT_IMPLEMENTED")
        selection(args.skill, args.all)
        if args.version is not None:
            version(args.version)
        result = preview(gh_transport(args.gh, releases=True,
                                      cwd=pathlib.Path(__file__).resolve().parent),
                         args.agents_root, scope=args.scope, operation=args.operation,
                         skills=args.skill, all_skills=args.all, catalog_version=args.version)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        code = str(exc) if isinstance(exc, CatalogError) else ""
        print("BLOCKED: " + (code if re.fullmatch(r"[A-Z][A-Z0-9_]{0,80}", code)
                             else "CLI_RUNTIME"), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0  # Successful read-only observation, never approval or applied update.


if __name__ == "__main__":
    sys.exit(main())
