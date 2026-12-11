#!/usr/bin/env python3
"""Aggregate two independently host/container-verified history shards.

Run only on trusted, same-run, exact-source receipts. No signature or
authenticity claim for arbitrary supplied files. Recompute the full reachable
inventory; fail closed on missing, stale, mixed or duplicate shards.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import pathlib
import re
import subprocess
import sys
import tempfile

from check_gitleaks_history import (git, inventory, shard_context, history_snapshot,
                                    SHARD_COUNT, SHARDED_MAX_BLOBS, OID)
from check_gitleaks_history_container import LIMIT, RULE, MAX_CONTAINERS
from check_gitleaks_review import VERSION
from check_nvidia_tier1 import require
from check_official_local_install import fixture_env, InstallCheckError

PREFIX = b"GITLEAKS_HISTORY_SHARD_CONTAINER_PASS: "
CONTROLS = ("host_parity", "frame_digest", "blob_identity",
            "synthetic_previous_content", "removed_marker_host_fixture")
COUNTS = ("distinct_blobs", "empty", "scanned_nonempty", "bytes_scanned")
FIELDS = {"execution", "scope", "shard", "by_rule", "version", *COUNTS,
          "findings", "verdict", "batches", "container_workers", *CONTROLS,
          "path_specific_rules", "unreachable_objects", "remote_unfetched_refs",
          "elapsed_seconds"}


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, "HISTORY_SHARD_DUPLICATE_KEY")
        result[key] = value
    return result


def read_report(path):
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    require(len(raw) <= LIMIT and raw.startswith(PREFIX) and raw.endswith(b"\n")
            and raw.count(b"\n") == 1, "HISTORY_SHARD_REPORT_FORMAT")
    return json.loads(raw[len(PREFIX):], object_pairs_hook=unique)


def aggregate(blobs, head, reports):
    require(isinstance(reports, list) and len(reports) == SHARD_COUNT,
            "HISTORY_SHARD_REPORT_COUNT")
    expected = [shard_context(blobs, index, head) for index in range(SHARD_COUNT)]
    seen, covered, rules = set(), set(), collections.Counter()
    totals = collections.Counter()
    elapsed = []
    for report in reports:
        require(isinstance(report, dict) and set(report) == FIELDS
                and report["execution"] == "PASS" and report["scope"] == "HISTORY_SHARD_DOCKER_ONLY"
                and report["version"] == VERSION
                and all(report[key] == "PASS" for key in CONTROLS)
                and report["path_specific_rules"] == "NOT_RUN"
                and report["unreachable_objects"] == report["remote_unfetched_refs"] == "NOT_SCANNED",
                "HISTORY_SHARD_REPORT_SCHEMA")
        context = report["shard"]
        require(isinstance(context, dict) and type(context.get("index")) is int
                and 0 <= context["index"] < SHARD_COUNT and context["index"] not in seen,
                "HISTORY_SHARD_REPORT_INDEX")
        index = context["index"]
        part, witness = expected[index]
        # Compare serialized context so bool/int equality cannot pass validation.
        require(json.dumps(context, sort_keys=True) == json.dumps(witness, sort_keys=True)
                and not (covered & set(part)), "HISTORY_SHARD_WITNESS")
        empty = sum(size == 0 for size in part.values())
        counts = dict(zip(COUNTS, (len(part), empty, len(part) - empty, sum(part.values()))))
        require(all(type(report[key]) is int and report[key] == value for key, value in counts.items()),
                "HISTORY_SHARD_COVERAGE")
        require(type(report["batches"]) is int and 1 <= report["batches"] <= len(part)
                and type(report["container_workers"]) is int
                and 1 <= report["container_workers"] <= MAX_CONTAINERS
                and type(report["elapsed_seconds"]) in (int, float)
                and math.isfinite(report["elapsed_seconds"]) and report["elapsed_seconds"] >= 0,
                "HISTORY_SHARD_METRICS")
        rows = report["by_rule"]
        require(isinstance(rows, list) and len(rows) <= 10000, "HISTORY_SHARD_RULES")
        per_shard = {}
        for row in rows:
            require(isinstance(row, dict) and set(row) == {"rule", "count"}
                    and isinstance(row["rule"], str) and RULE.fullmatch(row["rule"])
                    and row["rule"] not in per_shard and type(row["count"]) is int
                    and 0 < row["count"] <= 10000 * len(part), "HISTORY_SHARD_RULE")
            per_shard[row["rule"]] = row["count"]
        require(type(report["findings"]) is int and report["findings"] == sum(per_shard.values())
                and report["verdict"] == ("FINDINGS" if per_shard else "NO_FINDINGS"),
                "HISTORY_SHARD_FINDINGS")
        seen.add(index)
        covered.update(part)
        rules.update(per_shard)
        totals.update(counts)
        totals["batches"] += report["batches"]
        elapsed.append(report["elapsed_seconds"])
    require(seen == set(range(SHARD_COUNT)) and covered == set(blobs)
            and totals["distinct_blobs"] == len(blobs)
            and totals["bytes_scanned"] == sum(blobs.values()), "HISTORY_SHARD_FULL_COVERAGE")
    return {"execution": "PASS", "scope": "DISTINCT_REACHABLE_UTF8_BLOBS_SHARDED_DOCKER",
            "version": VERSION, "head": head, "snapshot_sha256": history_snapshot(blobs),
            "shards": SHARD_COUNT, **dict(totals), "findings": sum(rules.values()),
            "verdict": "FINDINGS" if rules else "NO_FINDINGS",
            "host_parity": "PASS", "frame_digest": "PASS", "blob_identity": "PASS",
            "synthetic_previous_content": "PASS", "removed_marker_host_fixture": "PASS",
            "path_specific_rules": "NOT_RUN", "unreachable_objects": "NOT_SCANNED",
            "remote_unfetched_refs": "NOT_SCANNED",
            "max_shard_seconds": max(elapsed), "sum_shard_seconds": sum(elapsed)}


def accept(repo, paths, expected_head):
    require(isinstance(expected_head, str) and OID.fullmatch(expected_head)
            and len(paths) == SHARD_COUNT, "HISTORY_SHARD_INPUT")
    repo = repo.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="tessera-history-aggregate-") as folder:
        env = fixture_env(pathlib.Path(folder))
        env.update({"GIT_NO_LAZY_FETCH": "1", "CI": "true"})
        def observe():
            head = git(repo, env, "rev-parse", "HEAD").strip().decode("ascii")
            require(head == expected_head, "HISTORY_SHARD_HEAD")
            return inventory(repo, env, max_blobs=SHARDED_MAX_BLOBS)
        before = observe()
        result = aggregate(before, expected_head, [read_report(path) for path in paths])
        require(observe() == before, "HISTORY_SHARD_REFS_CHANGED")
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=pathlib.Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--report", type=pathlib.Path, action="append", required=True)
    args = parser.parse_args()
    try:
        result = accept(args.repo, args.report, args.expected_head)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
        code = str(exc) if isinstance(exc, InstallCheckError) else ""
        if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,100}", code):
            code = "HISTORY_SHARD_AGGREGATE_FAILED"
        print("BLOCKED: " + code, file=sys.stderr)
        return 1
    print("GITLEAKS_HISTORY_SHARDED_PASS: " + json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
