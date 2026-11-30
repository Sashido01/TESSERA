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
    active = {name for name, row in rows.items()
              if row["status"] in HELD and not row["read_only"]}
    initial = len(active)
    accepted = []
    for item in result["selection"]:
        name = item["id"]
        row = rows[name]
        if not row["read_only"] and name not in active:
            if len(active) >= max_active:
                result["deferred"][name] = {"dependencies": [], "conflicts": [],
                                           "reason": "WRITE_BUDGET"}
                continue
            active.add(name)
        accepted.append(item)
    result["selection"] = accepted
    result["status"] = "READY_WORK" if accepted else "NO_READY_WORK"
    result["write_budget"] = {"max_active": max_active, "held": initial,
                              "after_selection": len(active)}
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
