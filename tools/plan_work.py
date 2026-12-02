#!/usr/bin/env python3
"""Read-only catalog adapter: cap new write streams in an advisory task plan."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "repository-workflow" / "scripts"))
from plan_tasks import HELD, MAX_BYTES, PlanError, plan, unique_pairs


def plan_work(data, max_active=2):
    if type(max_active) is not int or not 1 <= max_active <= 1000:
        raise PlanError("WORK_BUDGET_INVALID")
    result = plan(data)
    rows = {row["id"]: row for row in data["tasks"]}
    held = {name for name, row in rows.items()
            if row["status"] in HELD and not row["read_only"]}
    initial = len(held)
    accepted_new = set()
    budget_full = len(held) >= max_active
    for item in result["selection"]:
        name = item["id"]
        row = rows[name]
        if not row["read_only"] and name not in held:
            if initial + len(accepted_new) >= max_active:
                budget_full = True
                continue
            accepted_new.add(name)

    if budget_full:
        # Reuse the canonical planner after removing only new writes that cannot
        # fit. This lets its normal priority/conflict logic find a read-only
        # fallback in the same stream without duplicating that logic here.
        prior_deferred = result["deferred"]
        planning_data = dict(data)
        planning_data["tasks"] = []
        excluded = []
        for row in data["tasks"]:
            candidate = dict(row)
            if (candidate["status"] in {"READY", "CI_FAILED"} and
                    not candidate["read_only"] and candidate["id"] not in held and
                    candidate["id"] not in accepted_new):
                candidate["status"] = "BACKLOG"
                excluded.append(candidate["id"])
            planning_data["tasks"].append(candidate)
        result = plan(planning_data)
        for name in excluded:
            details = dict(prior_deferred.get(name, {}))
            details.update(result["deferred"].get(name, {}))
            details.update({"reason": "WRITE_BUDGET"})
            result["deferred"][name] = details

    after_selection = initial + sum(
        not rows[item["id"]]["read_only"] and item["id"] not in held
        for item in result["selection"])
    result["status"] = "READY_WORK" if result["selection"] else "NO_READY_WORK"
    result["write_budget"] = {"max_active": max_active, "held": initial,
                              "after_selection": after_selection}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument("--max-active", type=int, default=2)
    args = parser.parse_args()
    try:
        with args.tasks.open("rb") as source:
            raw = source.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise PlanError("PLAN_SIZE")
        result = plan_work(json.loads(raw, object_pairs_hook=unique_pairs), args.max_active)
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        print(str(exc) if isinstance(exc, PlanError) else "PLAN_INPUT_INVALID", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
