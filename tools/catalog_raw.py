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

from catalog_index import (CatalogError, MAX_CALLS, gh_transport, oid, require,
                           resolve, select_tag)
from profile_plan import (MAX_BYTES, MAX_DEPTH, MAX_ENTRIES, MAX_FILE,
                          MAX_TOTAL_READ, Budget, aliases, metadata,
                          ordinary_root, valid_name, read_resolution)
from skill_tree import git_oid, verify

MAX_STAGE_BYTES = min(MAX_TOTAL_READ, 32 * 1024 * 1024)


def prepare(get, resolution, destination, *, latest=False):
    """Fetch and verify all selected objects before creating any directories."""
    checked = read_resolution(json.dumps(resolution, sort_keys=True).encode())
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

    for row in checked["skills"]:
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

    refs = [(checked["catalog_ref"], checked["catalog_tag_object"])]
    refs.extend((row["ref"], row["tag_object"]) for row in checked["skills"])
    for ref, sha in refs:
        observed = request("git/ref/" + ref.removeprefix("refs/"))
        require(isinstance(observed, dict) and observed.get("ref") == ref
                and isinstance(observed.get("object"), dict)
                and observed["object"].get("type") == "tag"
                and observed["object"].get("sha") == oid(sha), "RAW_REF_CHANGED")
    if latest:
        require("refs/tags/v" + select_tag(request("git/matching-refs/tags/v")) ==
                checked["catalog_ref"], "RAW_LATEST_CHANGED")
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
    result = verify(destination, json.dumps(checked, sort_keys=True).encode())
    return {"status": "RAW_STAGE_VERIFIED", "catalog_ref": checked["catalog_ref"],
            "catalog_commit": checked["catalog_commit"], "skills": result["skills"],
            "bytes_written": total, "download_api_calls": calls,
            "install_authorized": False, "exclusive_access": "NOT_VERIFIED",
            "publication": "NOT_VERIFIED", "snapshot_atomic": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gh", type=pathlib.Path, required=True)
    parser.add_argument("--version")
    parser.add_argument("--operation", choices=("install", "update"), required=True)
    parser.add_argument("--destination", type=pathlib.Path, required=True)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--skill", action="append", default=[])
    scope.add_argument("--all", action="store_true")
    args = parser.parse_args()
    try:
        # Distinct bounded transport phases; the second rechecks live refs.
        resolution = resolve(gh_transport(args.gh), args.version, skills=args.skill,
                             all_skills=args.all, operation=args.operation)
        result = prepare(gh_transport(args.gh), resolution, args.destination,
                         latest=args.version is None)
        result["resolver_api_calls"] = resolution["api_calls"]
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("BLOCKED: " + (str(exc) if isinstance(exc, CatalogError) else "RAW_RUNTIME"),
              file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
