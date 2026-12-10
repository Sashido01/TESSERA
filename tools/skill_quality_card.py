#!/usr/bin/env python3
"""Read-only quality card over one supplied exact resolution and evidence register."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import catalog_index as catalog

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "project-audit" / "scripts"))
import evidence_core as evidence

DIMENSIONS = (
    "structure", "integrity", "provenance", "security", "deterministic_tests",
    "installation", "discovery", "explicit_use", "auto_use", "execution",
    "behavior", "enforcement", "compatibility", "performance", "regression",
)
RESOLUTION_LIMIT = 128 * 1024


class QualityCardError(ValueError):
    pass


def require(condition, code):
    if not condition:
        raise QualityCardError(code)


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def describe(resolution, *, skill, skill_version, catalog_version, context_sha256):
    """Bind the subject and supplied context; never authenticate an input receipt."""
    catalog.version(catalog_version)
    catalog.version(skill_version)
    require(isinstance(skill, str) and len(skill) <= 64
            and catalog.NAME.fullmatch(skill), "QUALITY_SKILL")
    require(isinstance(context_sha256, str) and evidence.SHA.fullmatch(context_sha256),
            "QUALITY_CONTEXT")
    require(isinstance(resolution, dict)
            and resolution.get("status") == "RESOLVED"
            and resolution.get("repository") == catalog.REPO
            and resolution.get("catalog_ref") == "refs/tags/v" + catalog_version
            and resolution.get("install_authorized") is False
            and resolution.get("selection") == "EXPLICIT"
            and type(resolution.get("selected_count")) is int
            and resolution["selected_count"] == 1, "QUALITY_RESOLUTION")
    rows = resolution.get("skills")
    require(isinstance(rows, list) and len(rows) == 1, "QUALITY_SELECTION")
    row = rows[0]
    keys = {"id", "path", "version", "ref", "tag_object", "commit", "tree"}
    require(isinstance(row, dict) and set(row) == keys and row["id"] == skill,
            "QUALITY_SELECTION")
    # Reuse the catalog's own strict ID/path/version/ref contract.
    pin = {key: row[key] for key in ("id", "path", "version", "ref")}
    catalog.parse_index(canonical({"schema_version": 1, "repository": catalog.REPO,
                                   "skills": [pin]}))
    require(row["version"] == skill_version, "QUALITY_SKILL_VERSION")
    for key in ("tag_object", "commit", "tree"):
        catalog.oid(row[key])
    subject = {
        "type": "skill",
        "repository": catalog.REPO,
        "catalog_version": catalog_version,
        "catalog_ref": resolution["catalog_ref"],
        "catalog_tag_object": catalog.oid(resolution.get("catalog_tag_object")),
        "catalog_commit": catalog.oid(resolution.get("catalog_commit")),
        "skill": dict(row),
        "context_sha256": context_sha256,
    }
    digest = hashlib.sha256(canonical({"schema_version": 1, "subject": subject})).hexdigest()
    return {
        "schema_version": 1,
        "status": "SUBJECT_DESCRIBED",
        "subject": subject,
        "snapshot_id": "quality-v1-" + digest,
        "snapshot_fingerprint": digest,
        "criteria_template": [{"id": name, "scope": "quality." + name, "evidence_ids": []}
                              for name in DIMENSIONS],
        "pin_verification": "NOT_VERIFIED",
        "context_verification": "NOT_VERIFIED",
        "source_authenticity": "NOT_VERIFIED",
        "implementation_status": "NOT_VERIFIED",
        "install_authorized": False,
    }


def card(resolution, register, *, skill, skill_version, catalog_version, context_sha256):
    result = describe(resolution, skill=skill, skill_version=skill_version, catalog_version=catalog_version,
                      context_sha256=context_sha256)
    require(isinstance(register, dict) and isinstance(register.get("snapshot"), dict),
            "QUALITY_REGISTER")
    snapshot = register["snapshot"]
    require(snapshot.get("id") == result["snapshot_id"]
            and snapshot.get("fingerprint") == result["snapshot_fingerprint"],
            "QUALITY_SNAPSHOT_MISMATCH")
    # Validate all rows, references and timestamps via the canonical evidence core.
    evaluated = evidence.evaluate(register)
    expected = {item["id"]: item["scope"] for item in result["criteria_template"]}
    actual = {item["id"]: item["scope"] for item in register["criteria"]}
    require(actual == expected, "QUALITY_CRITERIA")
    # Every supplied observation must be referenced by its own criterion.
    # Otherwise a caller could omit a supplied negative observation from a card.
    assigned = {item["scope"]: set(item["evidence_ids"]) for item in register["criteria"]}
    observed = {scope: set() for scope in expected.values()}
    for item in register["evidence"]:
        require(item["scope"] in observed, "QUALITY_EVIDENCE_SCOPE")
        observed[item["scope"]].add(item["id"])
    require(assigned == observed, "QUALITY_EVIDENCE_COVERAGE")
    result.pop("criteria_template")
    result.update({
        "status": "QUALITY_CARD_RECORDED",
        "register_sha256": evaluated["register_sha256"],
        "criteria": evaluated["criteria"],
        "counts": evaluated["counts"],
        "content_integrity": evaluated["content_integrity"],
        "readiness": "NOT_VERIFIED",
    })
    return result


def read_json(path, limit):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit, "QUALITY_INPUT_SIZE")
    return json.loads(raw, object_pairs_hook=evidence.unique_pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resolution", required=True, type=Path)
    parser.add_argument("--skill", required=True)
    parser.add_argument("--skill-version", required=True)
    parser.add_argument("--catalog-version", required=True)
    parser.add_argument("--context-sha256", required=True)
    parser.add_argument("--register", type=Path)
    args = parser.parse_args()
    try:
        resolution = read_json(args.resolution, RESOLUTION_LIMIT)
        kwargs = dict(skill=args.skill, skill_version=args.skill_version, catalog_version=args.catalog_version,
                      context_sha256=args.context_sha256)
        if args.register is None:
            result = describe(resolution, **kwargs)
        else:
            result = card(resolution, read_json(args.register, evidence.MAX_BYTES), **kwargs)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, RecursionError) as exc:
        known = (QualityCardError, catalog.CatalogError, evidence.EvidenceError)
        print(str(exc) if isinstance(exc, known) else "QUALITY_INPUT_INVALID", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
