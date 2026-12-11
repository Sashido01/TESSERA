"""Pure forward-layout model for same-version metadata migration.

Inputs are supplied observations, not independently verified evidence. No
filesystem access, journal writes, authorization, resume or rollback.
"""
from __future__ import annotations

from catalog_index import NAME, oid, require, version
from profile_recovery import PHASES, classify_layout, digest


def classify_forward(record, phase, snapshots):
    """Classify original profile/stage/backup positions by distinct digests.

    A historical plan record is not an ordinary update journal. The caller
    still needs independently verified bytes, lock ownership and journals.
    """
    require(isinstance(record, dict)
            and record.get("kind") == "SAME_VERSION_METADATA_REVIEW",
            "METADATA_RECOVERY_KIND")
    name = record.get("id")
    require(isinstance(name, str) and len(name) <= 64 and NAME.fullmatch(name),
            "METADATA_RECOVERY_ID")
    installed, old, new = (record.get(k) for k in ("installed", "old_proof", "new_proof"))
    require(all(isinstance(x, dict) for x in (installed, old, new)),
            "METADATA_RECOVERY_PROOF")
    v = installed.get("version")
    version(v)
    tree = oid(installed.get("tree"))
    require(all(p.get("id") == name and p.get("version") == v
                and oid(p.get("tree")) == tree for p in (old, new))
            and old.get("ref") == installed.get("ref")
            and new.get("ref") == "refs/tags/" + name + "/v" + v,
            "METADATA_RECOVERY_IDENTITY")
    old_raw, new_raw = digest(old.get("raw_sha256")), digest(new.get("raw_sha256"))
    old_bytes, new_bytes = digest(old.get("stage_sha256")), digest(new.get("stage_sha256"))
    require(old_raw == new_raw and old_bytes != new_bytes, "METADATA_RECOVERY_DIGESTS")
    require(isinstance(phase, str) and phase in PHASES
            and isinstance(snapshots, (list, tuple)) and len(snapshots) == 3,
            "METADATA_RECOVERY_INPUT")
    labels = []
    for value in snapshots:
        if value is None:
            labels.append("ABSENT")
            continue
        require(isinstance(value, (tuple, list)) and len(value) == 2,
                "METADATA_RECOVERY_SNAPSHOT")
        observed_version, observed_digest = value
        version(observed_version)
        digest(observed_digest)
        labels.append("OLD" if (observed_version, observed_digest) == (v, old_bytes)
                      else "NEW" if (observed_version, observed_digest) == (v, new_bytes)
                      else "OTHER")
    # Reuse only the ordinary two-rename layout table, never its journal
    # parser, manifest or write entry points.
    state = classify_layout("update", phase, labels)
    return {"status": "METADATA_FORWARD_MODEL_ONLY", "id": name, "phase": phase,
            "state": state, "layout": dict(zip(("profile", "stage", "backup"), labels)),
            "decision": "BLOCKED", "apply_authorized": False,
            "evidence": "CALLER_SUPPLIED_NOT_VERIFIED",
            "lock_ownership": "NOT_VERIFIED", "journal_authenticity": "NOT_VERIFIED",
            "exclusive_access": "NOT_VERIFIED", "snapshot_atomic": False}
