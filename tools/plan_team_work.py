#!/usr/bin/env python3
"""Read-only team projection for the existing advisory project planner.

One canonical project snapshot, explicit assignments and live read scopes.
Does not claim tasks, authenticate actors, lock resources or execute work.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan_work import plan_work
from plan_tasks import HELD, MAX_BYTES, PlanError, identifiers, overlaps, path_scope, plan, require, unique_pairs

MAX_TASKS = 128
MAX_PATHS = 32
RW_PREFIX = "team-rw-"


def _intersects(first, second):
    return any(overlaps(a, b) for a in first for b in second)


def plan_team_work(data, max_active=2):
    require(isinstance(data, dict) and set(data) == {
        "plan", "actor", "assignments", "live_read_scope"}, "TEAM_FORMAT")
    source = data["plan"]
    require(isinstance(source, dict) and isinstance(source.get("tasks"), list)
            and len(source["tasks"]) <= MAX_TASKS, "TEAM_SIZE")
    plan(source)  # Validate the original DAG before projecting task states.
    actor = identifiers([data["actor"]])[0]
    assignments, reads = data["assignments"], data["live_read_scope"]
    names = {row["id"] for row in source["tasks"]}
    require(isinstance(assignments, dict) and set(assignments) == names
            and isinstance(reads, dict) and set(reads) == names, "TEAM_SELECTION")
    rows = []
    scopes = {}
    excluded = {}
    for original in source["tasks"]:
        name = original["id"]
        owner = assignments[name]
        if owner is not None:
            identifiers([owner])
        live = reads[name]
        require(isinstance(live, list) and len(live) <= MAX_PATHS
                and len(original["write_scope"]) <= MAX_PATHS, "TEAM_SCOPE_LIMIT")
        scopes[name] = ({path_scope(p) for p in live},
                        {path_scope(p) for p in original["write_scope"]})
        require(not any(r.casefold().startswith(RW_PREFIX) for r in original["resources"]),
                "TEAM_RESOURCE_RESERVED")
        row = {**original, "resources": list(original["resources"])}
        if owner != actor and row["status"] in {"READY", "CI_FAILED"}:
            excluded[name] = "UNASSIGNED" if owner is None else "OTHER_ASSIGNEE"
            # Keep the reservation of an existing failed-CI task; do not make
            # another participant's READY task held or select their retry.
            row["status"] = "WAIT_OWNER" if row["status"] == "CI_FAILED" else "BACKLOG"
        rows.append(row)
    held_conflicts = []
    for i, first in enumerate(rows):
        a_read, a_write = scopes[first["id"]]
        for j in range(i + 1, len(rows)):
            second = rows[j]
            b_read, b_write = scopes[second["id"]]
            read_write = _intersects(a_read, b_write) or _intersects(b_read, a_write)
            if read_write:
                # Project a pairwise conflict onto the original resource model.
                resource = f"{RW_PREFIX}{i}-{j}"
                first["resources"].append(resource)
                second["resources"].append(resource)
            if first["status"] in HELD and second["status"] in HELD:
                shared = {r.casefold() for r in first["resources"]} & {
                    r.casefold() for r in second["resources"]}
                if shared or _intersects(a_write, b_write):
                    held_conflicts.append(sorted((first["id"], second["id"])))
    require(all(len(row["resources"]) <= 1000 for row in rows), "TEAM_RESOURCE_LIMIT")
    result = plan_work({"streams": source["streams"], "tasks": rows}, max_active)
    if held_conflicts:
        # Conflicting existing reservations need reconciliation, not another
        # recommendation based on an inconsistent declared snapshot.
        for item in result["selection"]:
            result["deferred"][item["id"]] = {"reason": "HELD_CONFLICT"}
        result["selection"] = []
        result["status"] = "NO_READY_WORK"
        result["write_budget"]["after_selection"] = result["write_budget"]["held"]
    return {**result, "team_state": "HELD_CONFLICT" if held_conflicts else "ADVISORY",
            "assignment_deferred": excluded, "held_conflicts": sorted(held_conflicts),
            "actor_authentication": "NOT_VERIFIED", "snapshot_freshness": "NOT_VERIFIED",
            "reservation": "NOT_ACQUIRED", "execution_authorized": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument("--max-active", type=int, default=2)
    args = parser.parse_args()
    try:
        with args.tasks.open("rb") as source:
            raw = source.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "PLAN_SIZE")
        result = plan_team_work(json.loads(raw, object_pairs_hook=unique_pairs), args.max_active)
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        print(str(exc) if isinstance(exc, PlanError) else "TEAM_INPUT_INVALID", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
