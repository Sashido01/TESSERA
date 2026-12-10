#!/usr/bin/env python3
"""Build a predeclared plan from the fixed read-only scenario pack; no agent execution."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

from skill_lift import canonical, evidence, read_json, plan_identity, require

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "tests" / "fixtures" / "skill-lift" / "microversion-pilot.json"
CONTEXT_FIELDS = ("model", "model_version", "harness", "harness_version", "os",
                  "permissions", "tools", "budget", "memory_policy", "settings",
                  "control_isolation", "activation_observer", "scoring_protocol")


def sha(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def prepare(pack, context):
    evidence.fields(context, CONTEXT_FIELDS)
    for value in context.values():
        evidence.bounded_text(value)
        require(value.strip().upper() not in ("UNKNOWN", "NOT_VERIFIED", "TBD", "NOT_RUN"),
                "LIFT_CONTEXT_UNSPECIFIED")
    evidence.fields(pack, ("schema_version", "cohort", "language", "subject", "cases"))
    require(type(pack["schema_version"]) is int and pack["schema_version"] == 1
            and pack["cohort"] == "pilot" and pack["language"] == "en",
            "LIFT_PACK_SCHEMA")
    require(isinstance(pack["cases"], list) and len(pack["cases"]) == 6, "LIFT_PACK_CASES")
    pairs = []
    for case in pack["cases"]:
        evidence.fields(case, ("id", "first_arm", "fixture", "prompt", "rubric"))
        require(isinstance(case["fixture"], dict) and isinstance(case["rubric"], dict),
                "LIFT_PACK_CASE")
        evidence.bounded_text(case["prompt"])
        pairs.append({"id": case["id"], "first_arm": case["first_arm"],
                      "fixture_sha256": sha({"language": pack["language"],
                                             "fixture": case["fixture"], "prompt": case["prompt"]}),
                      "rubric_sha256": sha(case["rubric"])})
    require(sum(row["first_arm"] == "with" for row in pairs) == 3, "LIFT_PACK_ORDER")
    plan = {"schema_version": 1, "subject_sha256": sha(pack["subject"]),
            "context_sha256": sha(context), "cohort": pack["cohort"], "pairs": pairs}
    plan_sha, _ = plan_identity(plan)
    return {"schema_version": 1, "status": "PLAN_DESCRIBED", "plan": plan,
            "plan_sha256": plan_sha, "pack_sha256": sha(pack),
            "pairs_planned": len(pairs), "trials_planned": len(pairs) * 2,
            "actual_execution": "NOT_VERIFIED", "context_equivalence": "NOT_VERIFIED",
            "subject_authenticity": "NOT_VERIFIED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = prepare(read_json(PACK, evidence.MAX_BYTES),
                         read_json(args.context, evidence.MAX_BYTES))
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        print("BLOCKED: LIFT_PILOT_INPUT_INVALID", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
