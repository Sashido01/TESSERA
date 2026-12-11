#!/usr/bin/env python3
"""Acquire exact selected Git trees into a new private staging directory.

Read-only GitHub GETs; no Git history, skill execution, profile or lockfile
changes. A caller must supply a trusted gh transport and exclusive staging
parent. A partially written stage is not accepted and is never overwritten.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import pathlib
import sys
import time
import subprocess

from catalog_index import (CatalogError, MAX_CALLS, gh_transport, oid, require,
                           resolve, select_tag, observe_historical_pin, observe_floating_main,
                           main_commit, verify_repository)
from profile_plan import (MAX_BYTES, MAX_DEPTH, MAX_ENTRIES, MAX_FILE,
                          MAX_TOTAL_READ, Budget, aliases, metadata,
                          ordinary_root, valid_name, read_resolution)
from skill_tree import git_oid, _verify_rows

MAX_STAGE_BYTES = min(MAX_TOTAL_READ, 32 * 1024 * 1024)


def _prepare_objects(get, rows, refs, destination, *, latest_ref=None, expected_main=None):
    """Internal shared acquisition; wrappers validate the applicable contract."""
    destination = pathlib.Path(destination)
    parent = ordinary_root(destination.parent)
    require(valid_name(destination.name), "RAW_DESTINATION")
    parent_id = (metadata(parent).st_dev, metadata(parent).st_ino)
    calls = 0
    total = 0
    material = {}
    blobs = {}
    trees = {}
    deadline = time.monotonic() + 120

    def request(path):
        nonlocal calls
        require(calls < MAX_CALLS and time.monotonic() < deadline, "RAW_API_BUDGET")
        calls += 1
        return get(path)

    def blob(sha, size):
        if sha not in blobs:
            obj = request("git/blobs/" + sha)
            require(isinstance(obj, dict) and obj.get("sha") == sha
                    and obj.get("encoding") == "base64"
                    and type(obj.get("size")) is int and obj["size"] == size
                    and isinstance(obj.get("content"), str)
                    and len(obj["content"]) <= MAX_FILE * 2, "RAW_BLOB")
            raw = base64.b64decode(obj["content"].replace("\n", ""), validate=True)
            require(len(raw) == size and git_oid("blob", raw) == sha, "RAW_BLOB_HASH")
            blobs[sha] = raw
        require(len(blobs[sha]) == size, "RAW_BLOB_SIZE")
        return blobs[sha]

    def tree(sha):
        if sha not in trees:
            obj = request("git/trees/" + sha)
            require(isinstance(obj, dict) and obj.get("sha") == sha
                    and obj.get("truncated") is False
                    and isinstance(obj.get("tree"), list)
                    and 0 < len(obj["tree"]) < MAX_ENTRIES, "RAW_TREE")
            rows, names = [], set()
            for row in obj["tree"]:
                require(isinstance(row, dict) and isinstance(row.get("path"), str)
                        and valid_name(row["path"])
                        and row["path"].casefold() not in names, "RAW_ENTRY")
                name = row["path"]
                names.add(name.casefold())
                kind, mode = row.get("type"), row.get("mode")
                require((kind, mode) in (("blob", "100644"), ("tree", "040000")),
                        "RAW_MODE")
                child = oid(row.get("sha"))
                size = row.get("size")
                require(kind == "tree" or type(size) is int and 0 <= size <= MAX_FILE,
                        "RAW_SIZE")
                rows.append((name, kind, child, size))
            wire = b"".join((b"40000" if kind == "tree" else b"100644") + b" "
                            + name.encode("ascii") + b"\0" + bytes.fromhex(child)
                            for name, kind, child, _ in sorted(
                                rows, key=lambda x: x[0].encode("ascii") +
                                (b"/" if x[1] == "tree" else b"")))
            require(git_oid("tree", wire) == sha, "RAW_TREE_HASH")
            trees[sha] = rows
        return trees[sha]

    for row in rows:
        files, directories = {}, set()
        skill_bytes = 0

        def walk(sha, prefix, depth):
            nonlocal total, skill_bytes
            require(depth < MAX_DEPTH, "RAW_DEPTH")
            for name, kind, child, size in tree(sha):
                rel = prefix + name
                require(len(files) + len(directories) + 1 < MAX_ENTRIES, "RAW_ENTRY_LIMIT")
                if kind == "tree":
                    directories.add(rel)
                    walk(child, rel + "/", depth + 1)
                else:
                    skill_bytes += size
                    total += size
                    require(skill_bytes <= MAX_BYTES and total <= MAX_STAGE_BYTES,
                            "RAW_BYTE_LIMIT")
                    files[rel] = blob(child, size)

        walk(oid(row["tree"]), "", 0)
        require("SKILL.md" in files and "VERSION" in files
                and files["VERSION"].decode("utf-8").strip() == row["version"],
                "RAW_METADATA")
        material[row["id"]] = (files, directories)

    for ref, sha in refs:
        observed = request("git/ref/" + ref.removeprefix("refs/"))
        require(isinstance(observed, dict) and observed.get("ref") == ref
                and isinstance(observed.get("object"), dict)
                and observed["object"].get("type") == "tag"
                and observed["object"].get("sha") == oid(sha), "RAW_REF_CHANGED")
    if latest_ref is not None:
        require("refs/tags/v" + select_tag(request("git/matching-refs/tags/v")) ==
                latest_ref, "RAW_LATEST_CHANGED")
    if expected_main is not None:
        require(main_commit(request) == expected_main, "RAW_FLOATING_MAIN_CHANGED")
        verify_repository(request)
    require(time.monotonic() < deadline, "RAW_API_BUDGET")
    require((metadata(ordinary_root(parent)).st_dev, metadata(parent).st_ino) == parent_id
            and not aliases(parent, {destination.name.casefold()}, Budget()),
            "RAW_PARENT_CHANGED")
    destination.mkdir(mode=0o700)  # No exist_ok: refuse any preexisting entry.
    ordinary_root(destination)
    for name, (files, directories) in material.items():
        skill = destination / name
        # Private outer root; internal modes match the ordinary gh stage.
        skill.mkdir(mode=0o755)
        if os.name != "nt":
            skill.chmod(0o755)
        for rel in sorted(directories, key=lambda n: (n.count("/"), n)):
            folder = skill / rel
            folder.mkdir(mode=0o755)
            if os.name != "nt":
                folder.chmod(0o755)
        for rel, data in files.items():
            path = skill / rel
            ordinary_root(path.parent)
            with path.open("xb") as stream:
                require(stream.write(data) == len(data), "RAW_WRITE")
            if os.name != "nt":
                path.chmod(0o644)
    proofs, _ = _verify_rows(destination, rows)
    return proofs, total, calls


def prepare(get, resolution, destination, *, latest=False):
    """Fetch and verify all selected objects before creating any directories."""
    checked = read_resolution(json.dumps(resolution, sort_keys=True).encode())
    refs = [(checked["catalog_ref"], checked["catalog_tag_object"])]
    refs.extend((row["ref"], row["tag_object"]) for row in checked["skills"])
    proofs, total, calls = _prepare_objects(
        get, checked["skills"], refs, destination,
        latest_ref=checked["catalog_ref"] if latest else None)
    return {"status": "RAW_STAGE_VERIFIED", "catalog_ref": checked["catalog_ref"],
            "catalog_commit": checked["catalog_commit"], "skills": proofs,
            "bytes_written": total, "download_api_calls": calls,
            "install_authorized": False, "exclusive_access": "NOT_VERIFIED",
            "publication": "NOT_VERIFIED", "snapshot_atomic": False}


def prepare_history(get, destination, *, skill, skill_version, anchor_version, recorded_tree):
    """Acquire one explicit historical tree, never a current install receipt."""
    observed = observe_historical_pin(get, skill=skill, skill_version=skill_version,
                                     anchor_version=anchor_version, recorded_tree=recorded_tree)
    anchor, row = observed["historical_anchor"], observed["skill"]
    refs = [(anchor["ref"], anchor["tag_object"]), (row["ref"], row["tag_object"])]
    proofs, total, calls = _prepare_objects(get, [row], refs, destination)
    return {"status": "HISTORICAL_RAW_STAGE_VERIFIED", "repository": observed["repository"],
            "historical_anchor": anchor, "skills": proofs, "bytes_written": total,
            "resolver_api_calls": observed["api_calls"], "download_api_calls": calls,
            "install_authorized": False, "apply_authorized": False,
            "repository_identity": "NOT_VERIFIED", "local_state": "NOT_VERIFIED",
            "exclusive_access": "NOT_VERIFIED", "publication": "NOT_VERIFIED",
            "snapshot_atomic": False}


def prepare_floating(get, destination, *, skill, skill_version, anchor_version,
                     recorded_tree, observed_ref):
    """Acquire one exact historical witness, not a current or pinned resolution."""
    observed = observe_floating_main(get, skill=skill, skill_version=skill_version,
                                     anchor_version=anchor_version, recorded_tree=recorded_tree,
                                     observed_ref=observed_ref)
    anchor, row = observed["historical_anchor"], observed["skill"]
    refs = [(anchor["ref"], anchor["tag_object"])]
    proofs, total, calls = _prepare_objects(get, [row], refs, destination,
                                            expected_main=observed["observed_main_commit"])
    return {"status": "HISTORICAL_FLOATING_RAW_STAGE_VERIFIED",
            "repository": observed["repository"], "repository_id": observed["repository_id"],
            "historical_anchor": anchor, "observed_main_commit": observed["observed_main_commit"],
            "skills": proofs, "bytes_written": total, "download_api_calls": calls,
            "resolver_api_calls": observed["api_calls"], "install_commit": "NOT_VERIFIED",
            "install_authorized": False, "apply_authorized": False, "local_state": "NOT_VERIFIED",
            "exclusive_access": "NOT_VERIFIED", "snapshot_atomic": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gh", type=pathlib.Path, required=True)
    parser.add_argument("--version")
    parser.add_argument("--operation", choices=("install", "update"), required=True)
    parser.add_argument("--destination", type=pathlib.Path, required=True)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--skill", action="append", default=[])
    scope.add_argument("--all", action="store_true")
    parser.add_argument("--history", action="store_true", help="Acquire one explicit pre-index historical pin")
    parser.add_argument("--skill-version")
    parser.add_argument("--anchor-version")
    parser.add_argument("--recorded-tree")
    parser.add_argument("--floating", action="store_true", help="Use an older main-ancestor witness")
    parser.add_argument("--observed-ref", choices=("main", "refs/heads/main"))
    args = parser.parse_args()
    try:
        require(args.floating == (args.observed_ref is not None)
                and (not args.floating or args.history), "RAW_FLOATING_ARGUMENTS")
        if args.history:
            require(args.operation == "update" and args.version is None and not args.all
                    and len(args.skill) == 1 and all((args.skill_version, args.anchor_version,
                                                     args.recorded_tree)), "RAW_HISTORY_ARGUMENTS")
            common = dict(skill=args.skill[0], skill_version=args.skill_version,
                          anchor_version=args.anchor_version, recorded_tree=args.recorded_tree)
            if args.floating:
                result = prepare_floating(gh_transport(args.gh), args.destination,
                                          observed_ref=args.observed_ref, **common)
            else:
                result = prepare_history(gh_transport(args.gh), args.destination, **common)
        else:
            require(not any(x is not None for x in (args.skill_version, args.anchor_version,
                                                     args.recorded_tree)), "RAW_HISTORY_ARGUMENTS")
            # Distinct bounded transport phases; the second rechecks live refs.
            resolution = resolve(gh_transport(args.gh), args.version, skills=args.skill,
                                 all_skills=args.all, operation=args.operation)
            result = prepare(gh_transport(args.gh), resolution, args.destination,
                             latest=args.version is None)
            result["resolver_api_calls"] = resolution["api_calls"]
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        print("BLOCKED: " + (str(exc) if isinstance(exc, CatalogError) else "RAW_RUNTIME"),
              file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
