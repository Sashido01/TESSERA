"""Offline quality-card contract; synthetic receipts are not real acceptance."""
from copy import deepcopy
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import skill_quality_card as q


def resolution():
    return {
        "status": "RESOLVED", "repository": q.catalog.REPO,
        "catalog_ref": "refs/tags/v0.1.3", "catalog_tag_object": "a" * 40,
        "catalog_commit": "b" * 40, "selection": "EXPLICIT",
        "selected_count": 1, "install_authorized": False,
        "skills": [{"id": "microversion-release", "path": "skills/microversion-release",
                    "version": "0.0.13", "ref": "refs/tags/microversion-release/v0.0.13",
                    "tag_object": "c" * 40, "commit": "d" * 40, "tree": "e" * 40}],
    }


ARGS = dict(skill="microversion-release", skill_version="0.0.13",
            catalog_version="0.1.3", context_sha256="f" * 64)


def register(subject):
    return {
        "schema_version": 1,
        "snapshot": {"id": subject["snapshot_id"], "fingerprint": subject["snapshot_fingerprint"],
                     "as_of": "2026-12-10T00:00:00Z"},
        "evidence": [],
        "criteria": deepcopy(subject["criteria_template"]),
    }


def add(data, name, result, *, scope="quality.structure", kind="CHECK", digest=None, attach=True):
    snapshot = data["snapshot"]
    data["evidence"].append({
        "id": name, "snapshot_id": snapshot["id"],
        "fingerprint": snapshot["fingerprint"] if digest is None else digest,
        "scope": scope, "kind": kind, "result": result,
        "source": "synthetic fixture", "observed_at": snapshot["as_of"],
        "limitations": [],
    })
    if attach:
        next(item for item in data["criteria"] if item["scope"] == scope)["evidence_ids"].append(name)


class QualityCardTests(unittest.TestCase):
    def setUp(self):
        self.resolution = resolution()
        self.subject = q.describe(self.resolution, **ARGS)
        self.register = register(self.subject)

    def evaluate(self):
        return q.card(self.resolution, self.register, **ARGS)

    def structure(self):
        return next(item for item in self.evaluate()["criteria"] if item["id"] == "structure")

    def test_empty_register_never_claims_quality(self):
        result = self.evaluate()
        self.assertEqual(result["counts"], {"NOT_VERIFIED": len(q.DIMENSIONS)})
        self.assertEqual(result["pin_verification"], "NOT_VERIFIED")
        self.assertEqual(result["readiness"], "NOT_VERIFIED")
        self.assertFalse(result["install_authorized"])

    def test_exact_record_is_not_attestation(self):
        add(self.register, "check1", "PASS")
        self.assertEqual(self.structure()["state"], "PASS_RECORDED")
        self.assertEqual(self.evaluate()["source_authenticity"], "NOT_VERIFIED")

    def test_fail_conflicts_with_pass(self):
        add(self.register, "positive", "PASS")
        add(self.register, "negative", "FAIL")
        self.assertEqual(self.structure()["state"], "CONFLICTING")

    def test_stale_fingerprint(self):
        add(self.register, "old", "PASS", digest="0" * 64)
        self.assertEqual(self.structure()["state"], "STALE")

    def test_owner_report_is_indirect(self):
        add(self.register, "owner", "PASS", kind="OWNER_REPORT")
        self.assertEqual(self.structure()["state"], "NOT_VERIFIED")

    def test_wrong_ref_rejected(self):
        self.resolution["skills"][0]["ref"] = "refs/tags/microversion-release/v0.0.12"
        with self.assertRaisesRegex(q.catalog.CatalogError, "CATALOG_PIN"):
            q.describe(self.resolution, **ARGS)

    def test_wrong_catalog_or_skill_rejected(self):
        for change in ({"catalog_version": "0.1.2"}, {"skill": "project-audit"}):
            with self.subTest(change=change), self.assertRaises(q.QualityCardError):
                q.describe(self.resolution, **{**ARGS, **change})

    def test_wrong_expected_skill_version_rejected(self):
        with self.assertRaisesRegex(q.QualityCardError, "QUALITY_SKILL_VERSION"):
            q.describe(self.resolution, **{**ARGS, "skill_version": "0.0.12"})

    def test_invalid_selection_or_permission(self):
        for change in ({"selected_count": True}, {"selection": "ALL"}, {"install_authorized": True}):
            with self.subTest(change=change), self.assertRaisesRegex(q.QualityCardError, "QUALITY_RESOLUTION"):
                q.describe({**self.resolution, **change}, **ARGS)

    def test_changed_context_and_tree_change_identity(self):
        self.resolution["skills"][0]["tree"] = "0" * 40
        self.assertNotEqual(q.describe(self.resolution, **ARGS)["snapshot_id"], self.subject["snapshot_id"])
        self.assertNotEqual(q.describe(resolution(), **{**ARGS, "context_sha256": "0" * 64})["snapshot_id"],
                            self.subject["snapshot_id"])
        with self.assertRaisesRegex(q.QualityCardError, "SNAPSHOT_MISMATCH"):
            self.evaluate()

    def test_missing_criterion_rejected(self):
        self.register["criteria"].pop()
        with self.assertRaisesRegex(q.QualityCardError, "QUALITY_CRITERIA"):
            self.evaluate()

    def test_omitted_negative_rejected(self):
        add(self.register, "positive", "PASS")
        add(self.register, "negative", "FAIL", attach=False)
        with self.assertRaisesRegex(q.QualityCardError, "QUALITY_EVIDENCE_COVERAGE"):
            self.evaluate()

    def test_unrelated_observation_rejected(self):
        add(self.register, "unrelated", "PASS", scope="outside", attach=False)
        with self.assertRaisesRegex(q.QualityCardError, "QUALITY_EVIDENCE_SCOPE"):
            self.evaluate()

    def test_invalid_context(self):
        with self.assertRaisesRegex(q.QualityCardError, "QUALITY_CONTEXT"):
            q.describe(self.resolution, **{**ARGS, "context_sha256": "unknown"})


if __name__ == "__main__":
    unittest.main()
