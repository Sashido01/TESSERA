"""Coordinate existing file and lockfile journals in an exclusive profile.

Requires independently trusted, approved preflight, original lock bytes and
desired lock bytes. No authorization, isolation or durability is inferred
from the receipt. No automatic retry or rollback on failure.
"""
from __future__ import annotations

from catalog_index import CatalogError, require
from profile_plan import Budget, aliases, disjoint, metadata, ordinary_root, inventory, snapshot
from profile_batch_apply import RECEIPT, execute, manifest, observe_batch, receipt_bytes
from profile_journal import scan, encode
from profile_recovery import inspect
from profile_move import absent
from profile_rollback import restore
import profile_lock as lock


def roots_guard(file_roots, lock_roots):
    paths = [ordinary_root(p) for p in (*file_roots, *lock_roots)]
    profile, current = paths[0], paths[4]
    # The normal ~/.agents/skills profile may be directly inside lock root.
    if profile == current / "skills":
        disjoint(paths[:4] + paths[5:])
        disjoint(paths[1:4] + paths[4:])
    else:
        disjoint(paths)
    original = [(metadata(p).st_dev, metadata(p).st_ino) for p in paths]
    require(len({x[0] for x in original}) == 1, "TRANSACTION_VOLUME")

    def stable():
        require([(metadata(ordinary_root(p)).st_dev, metadata(p).st_ino)
                 for p in paths] == original, "TRANSACTION_ROOT_CHANGED")
    return stable


def lock_receipt(before, after):
    return lock.encoded({"version": 1, "before_sha256": lock.dig(before),
                         "after_sha256": lock.dig(after)})


def phase(roots, before, after):
    current, stage, backup, journal = roots
    lock.parse(before)
    require(after is not None, "TRANSACTION_LOCK_AFTER")
    lock.parse(after)
    state = tuple(lock.observed(p) for p in (current, stage, backup))
    raw = receipt_bytes(journal / "lock-change.json")
    if before == after:
        require(raw is None and state == (before, None, None), "TRANSACTION_NOOP_LAYOUT")
        return "NOOP"
    if raw is None:
        require(state == (before, None, None), "TRANSACTION_LOCK_LAYOUT")
        return "PREPARE"
    require(raw == lock_receipt(before, after), "TRANSACTION_LOCK_RECEIPT")
    if state == (before, None, None):
        return "PREPARE"
    if state == (before, after, None):
        return "PREPARED"
    if state == (None, after, before):
        return "MOVED"
    if state == (after, None, before):
        return "APPLIED"
    raise CatalogError("TRANSACTION_LOCK_LAYOUT")


def complete(file_roots, contract, *, reverse=None):
    """Observe forward receipts and all unaffected file layouts without writes."""
    profile, stage, backup, logs = file_roots
    _, raw = manifest(contract)
    require(receipt_bytes(logs / RECEIPT) == raw, "TRANSACTION_BATCH_RECEIPT")
    budget = Budget()
    names = {r["id"] for r in contract["records"] + contract["skipped"]}
    require(not any(aliases(p, names, budget) for p in (profile, stage, backup)),
            "TRANSACTION_ALIAS")
    for record in contract["records"]:
        log = ordinary_root(logs / record["id"])
        history = scan(log / "forward")
        require(bool(history) and history[0] == record and history[-1]["phase"] == "VERIFIED"
                and not scan(log / "cancel"), "TRANSACTION_FILES_INCOMPLETE")
        if record["id"] != reverse:
            require(not scan(log / "rollback"), "TRANSACTION_REVERSE_STARTED")
            outcome = inspect(profile, stage, backup, encode(history[-1]), budget=budget)
            require(outcome["status"] == "OBSERVATION_ONLY", "TRANSACTION_FILE_LAYOUT")
    for row in contract["skipped"]:
        for root in (profile, stage):
            target = root / row["id"]
            require(snapshot(target, inventory(target, budget), budget) ==
                    (row["version"], row["sha256"]), "TRANSACTION_SKIP_CHANGED")
        absent(backup / row["id"])


def observe_forward_recovery(file_roots, lock_roots, contract, before, after):
    """Read-only forward recovery diagnosis of independently supplied evidence.

    Not an approval or a resume command; reverse or historical transactions
    cannot be represented here. The caller must establish root ownership.
    """
    require(len(file_roots) == len(lock_roots) == 4, "TRANSACTION_ROOT_COUNT")
    stable = roots_guard(file_roots, lock_roots)
    normalized, raw = manifest(contract)
    # A normal lock plan changes its selected pin rows for every actionable
    # install/update; only an all-skipped batch may have identical lock bytes.
    require((before == after) == (not normalized["records"]),
            "TRANSACTION_LOCK_PLAN_ACTION_MISMATCH")

    def observe():
        stable()
        lock_receipt_before = receipt_bytes(lock_roots[3] / "lock-change.json")
        lock_state = phase(lock_roots, before, after)
        files = observe_batch(*file_roots, contract)
        if lock_state == "PREPARE":
            require(files["receipt"] == "ABSENT", "TRANSACTION_FILES_BEFORE_LOCK")
        if lock_state in ("MOVED", "APPLIED"):
            require(not files["pending"] and files["receipt"] == "MATCH",
                    "TRANSACTION_FILES_INCOMPLETE")
            complete(file_roots, contract)
        require(phase(lock_roots, before, after) == lock_state
                and receipt_bytes(lock_roots[3] / "lock-change.json") == lock_receipt_before,
                "TRANSACTION_LOCK_CHANGED")
        stable()
        return lock_state, files, lock.dig(lock_receipt_before)

    first = observe()
    require(observe() == first and manifest(contract)[1] == raw,
            "TRANSACTION_RECOVERY_CHANGED")
    lock_state, files, receipt_sha = first
    return {"status": "FORWARD_RECOVERY_OBSERVATION_ONLY", "lock_phase": lock_state,
            **files, "lock_receipt_sha256": receipt_sha, "before_lock_sha256": lock.dig(before),
            "after_lock_sha256": lock.dig(after),
            "decision": "BLOCKED", "reason": "RECOVERY_AUTHORITY_NOT_VERIFIED",
            "apply_authorized": False, "exclusive_access": "NOT_VERIFIED",
            "journal_authenticity": "NOT_VERIFIED", "durability": "NOT_VERIFIED",
            "snapshot_atomic": False}


def apply(file_roots, lock_roots, contract, before, after):
    """Prepare lock, apply/resume the file batch, then apply/resume lock.

    No profile changes if the lock is inconsistent. A partially moved lock
    is accepted only with verified completed file journals and layouts.
    """
    stable = roots_guard(file_roots, lock_roots)
    manifest(contract)
    current = phase(lock_roots, before, after)
    if current in ("MOVED", "APPLIED"):
        complete(file_roots, contract)
    elif current == "PREPARE":
        lock.swap(*lock_roots, before, after, prepare=True)
    stable()
    result = execute(*file_roots, contract)
    complete(file_roots, contract)
    stable()
    require(phase(lock_roots, before, after) in ("NOOP", "PREPARED", "MOVED", "APPLIED"),
            "TRANSACTION_LOCK_CHANGED")
    state = lock.swap(*lock_roots, before, after)
    stable()
    return {**result, "status": "TRANSACTION_COMPLETED_OBSERVED", "lockfile": state}


def rollback(file_roots, lock_roots, reverse_roots, contract, before, after,
             name, new_row, old_row):
    """Explicit rollback of one updated skill, retaining all other changes."""
    require(reverse_roots[0] == lock_roots[0], "TRANSACTION_LOCK_ROOT")
    stable = roots_guard(file_roots, lock_roots + reverse_roots[1:])
    require(any(r["id"] == name and r["operation"] == "update"
                for r in contract["records"]), "TRANSACTION_ROLLBACK_SCOPE")
    _, stage, backup, journal = lock_roots
    require(before is not None and lock.observed(stage) is None
            and lock.observed(backup) == before
            and receipt_bytes(journal / "lock-change.json") == lock_receipt(before, after),
            "TRANSACTION_FORWARD_LOCK")
    complete(file_roots, contract, reverse=name)
    restored = lock.rollback_one(after, before, name, new_row, old_row)
    current = phase(reverse_roots, after, restored)
    profile, stage, backup, logs = file_roots
    forward = logs / name / "forward"
    reverse = logs / name / "rollback"
    if current in ("MOVED", "APPLIED"):
        history = scan(reverse)
        require(bool(history) and history[-1]["phase"] == "VERIFIED",
                "TRANSACTION_REVERSE_INCOMPLETE")
    elif current == "PREPARE":
        lock.swap(*reverse_roots, after, restored, prepare=True)
    stable()
    result = restore(profile, stage, backup, forward, reverse)
    complete(file_roots, contract, reverse=name)
    stable()
    state = lock.swap(*reverse_roots, after, restored)
    stable()
    return {**result, "status": "TRANSACTION_ROLLBACK_OBSERVED", "lockfile": state}
