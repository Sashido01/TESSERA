"""Lockfile planning and recoverable no-overwrite moves for exclusive profiles.

Only the caller can establish source provenance, profile ownership and exclusive
access. This is not a lock against concurrent gh processes. Never touch another
profile, infer authorization from a receipt, or publish lockfile contents.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import stat
import unicodedata

from catalog_index import CatalogError, REPO, decode, require
from profile_batch_apply import manifest, write_receipt, receipt_bytes
from profile_move import absent, native_move
from profile_plan import (identity, metadata, ordinary_root, disjoint,
                          read_resolution, read_file, aliases, Budget)

NAME = ".skill-lock.json"
LIMIT = 128 * 1024
KEYS = {"source", "sourceType", "sourceUrl", "skillPath", "skillFolderHash",
        "installedAt", "updatedAt", "pinnedRef"}


def parse(raw):
    obj = {"version": 3, "skills": {}} if raw is None else decode(raw, LIMIT)
    require(isinstance(obj, dict) and type(obj.get("version")) is int
            and obj["version"] == 3 and isinstance(obj.get("skills"), dict)
            and len(obj["skills"]) <= 4096, "LOCK_SCHEMA")
    return obj


def encoded(obj):
    raw = (json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    require(len(raw) <= LIMIT, "LOCK_SIZE")
    return raw


def selected_aliases(rows, names):
    for key in rows:
        folded = unicodedata.normalize("NFKC", key).rstrip(" .").casefold()
        require(folded not in names or key == folded, "LOCK_NAME_ALIAS")


def pin(entry, row):
    expected = {"source": REPO, "sourceType": "github",
                "sourceUrl": "https://github.com/" + REPO + ".git",
                "skillPath": "skills/" + row["id"] + "/SKILL.md",
                "skillFolderHash": row["tree"], "pinnedRef": row["ref"]}
    require(isinstance(entry, dict) and set(entry) == KEYS
            and all(entry.get(k) == v for k, v in expected.items())
            and all(isinstance(entry.get(k), str) and 0 < len(entry[k]) <= 64
                    for k in ("installedAt", "updatedAt")), "LOCK_PIN")


def plan(current, incoming, previous, preflight, previous_resolution):
    """Return exact desired bytes after a fully verified skill preflight.

    Both incoming and previous locks are independently obtained from actual gh
    installations in isolated homes, not reconstructed from a local edit.
    None is permitted only for an absent lockfile. No file is written here.
    """
    contract, _ = manifest(preflight)
    current_obj, fresh, old = map(parse, (current, incoming, previous))
    pins = {row["id"]: row for row in contract["pins"]}
    prior = {} if previous_resolution is None else {
        row["id"]: row for row in read_resolution(previous_resolution)["skills"]}
    updates = {row["id"]: row for row in contract["records"] if row["operation"] == "update"}
    require(set(prior) == set(updates) and set(old["skills"]) == set(updates)
            and set(fresh["skills"]) == set(pins), "LOCK_SELECTION")
    for obj in (current_obj, fresh, old):
        selected_aliases(obj["skills"], set(pins))
    for name, row in pins.items():
        pin(fresh["skills"][name], row)
    for name, row in prior.items():
        require(row["version"] == updates[name]["old_version"], "LOCK_OLD_VERSION")
        pin(old["skills"][name], row)
    # Validate all rows before modifying the detached JSON object.
    for record in contract["records"]:
        name = record["id"]
        if record["operation"] == "install":
            require(name not in current_obj["skills"], "LOCK_INSTALL_COLLISION")
        else:
            pin(current_obj["skills"].get(name), prior[name])
    for row in contract["skipped"]:
        pin(current_obj["skills"].get(row["id"]), pins[row["id"]])
    if not contract["records"]:
        require(current is not None, "LOCK_MISSING")
        return current
    for record in contract["records"]:
        name = record["id"]
        entry = dict(fresh["skills"][name])
        if record["operation"] == "update":
            entry["installedAt"] = current_obj["skills"][name]["installedAt"]
        current_obj["skills"][name] = entry
    return encoded(current_obj)


def rollback_one(current, original, name, new_row, old_row):
    """Restore only the verified prior entry; preserve every neighboring row."""
    require(name == new_row["id"] == old_row["id"], "LOCK_ROLLBACK_NAME")
    now, old = parse(current), parse(original)
    selected_aliases(now["skills"], {name})
    selected_aliases(old["skills"], {name})
    pin(now["skills"].get(name), new_row)
    pin(old["skills"].get(name), old_row)
    now["skills"][name] = old["skills"][name]
    return encoded(now)


def observed(root):
    root = ordinary_root(root)
    require(not aliases(root, {NAME}, Budget()), "LOCK_FILE_ALIAS")
    path = root / NAME
    try:
        info = metadata(path)
    except FileNotFoundError:
        return None
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and info.st_dev == metadata(root).st_dev and 0 < info.st_size <= LIMIT,
            "LOCK_FILE")
    raw = read_file(path, info)
    parse(raw)
    return raw


def dig(raw):
    return None if raw is None else hashlib.sha256(raw).hexdigest()


def change_receipt(before, after):
    return encoded({"version": 1, "before_sha256": dig(before),
                    "after_sha256": dig(after)})


def classify_change(before, after, state, raw):
    """Pure lock layout table; caller validates bounded byte observations.

    State is (current, stage, backup) in the direction of this change.
    A matching receipt is not authenticated authority. No filesystem access.
    """
    if before == after:
        require(raw is None and state == (before, None, None), "TRANSACTION_NOOP_LAYOUT")
        return "NOOP"
    if raw is None:
        require(state == (before, None, None), "TRANSACTION_LOCK_LAYOUT")
        return "PREPARE"
    require(raw == change_receipt(before, after), "TRANSACTION_LOCK_RECEIPT")
    if state == (before, None, None):
        return "PREPARE"
    if state == (before, after, None):
        return "PREPARED"
    if state == (None, after, before):
        return "MOVED"
    if state == (after, None, before):
        return "APPLIED"
    raise CatalogError("TRANSACTION_LOCK_LAYOUT")


def move(source, destination, expected):
    first, second = metadata(ordinary_root(source)), metadata(ordinary_root(destination))
    require(first.st_dev == second.st_dev and expected is not None
            and observed(source) == expected and observed(destination) is None,
            "LOCK_MOVE_STATE")
    info = metadata(source / NAME)
    require(identity(metadata(source)) == identity(first)
            and identity(metadata(destination)) == identity(second), "LOCK_MOVE_ROOT")
    absent(destination / NAME)
    native_move(source, destination, NAME, first, second)
    require(observed(source) is None and observed(destination) == expected
            and metadata(destination / NAME).st_ino == info.st_ino,
            "LOCK_MOVE_POSTCHECK")


def swap(current, stage, backup, journal, before, after, *, prepare=False):
    """Explicit recoverable change, only in exclusive same-volume directories.

    prepare=True writes the receipt and desired lockfile into private staging,
    but never changes the current lock. Call before any skill file mutation.
    prepare=False applies or resumes using the exact same independent plan.
    The original lockfile is retained in backup. Partial writes fail closed.
    """
    roots = [ordinary_root(p) for p in (current, stage, backup, journal)]
    disjoint(roots)
    ids = [(metadata(p).st_dev, metadata(p).st_ino) for p in roots]
    require(len({x[0] for x in ids}) == 1, "LOCK_CROSS_DEVICE")
    parse(before)
    require(after is not None, "LOCK_AFTER")
    parse(after)
    receipt = journal / "lock-change.json"
    contract = change_receipt(before, after)

    def state():
        require([(metadata(ordinary_root(p)).st_dev, metadata(p).st_ino)
                 for p in roots] == ids, "LOCK_ROOT_CHANGED")
        return tuple(observed(p) for p in roots[:3])

    if before == after:
        require(state() == (before, None, None) and receipt_bytes(receipt) is None,
                "LOCK_NOOP_STATE")
        return "LOCK_NOOP"
    first = (before, after, None)
    middle = (None, after, before)
    final = (after, None, before)
    existing = receipt_bytes(receipt)
    require(existing is None or existing == contract, "LOCK_RECEIPT")
    if existing is None:
        require(prepare and state() == (before, None, None), "LOCK_PREPARE_STATE")
        write_receipt(receipt, contract)
        existing = contract
    current_state = state()
    # Resume a receipt written before creation of private stage.
    if prepare and current_state == (before, None, None):
        write_receipt(stage / NAME, after)
        current_state = state()
    require(receipt_bytes(receipt) == contract and current_state in (first, middle, final),
            "LOCK_LAYOUT")
    if prepare:
        require(current_state == first, "LOCK_ALREADY_STARTED")
        return "LOCK_PREPARED"
    if before is not None and current_state == first:
        move(current, backup, before)
        current_state = state()
    if current_state == middle:
        move(stage, current, after)
    require(state() == final and receipt_bytes(receipt) == contract, "LOCK_POSTCHECK")
    return "LOCK_APPLIED"
