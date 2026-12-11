import base64
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import catalog_index as c


def index():
    return {"schema_version": 1, "repository": c.REPO, "skills": [
        {"id": "alpha", "path": "skills/alpha", "version": "0.0.1",
         "ref": "refs/tags/alpha/v0.0.1"}]}


def encoded(obj):
    return json.dumps(obj).encode()


class CatalogIndexTests(unittest.TestCase):
    def test_repository_source_not_older_than_published_pins(self):
        rows = c.check_source(ROOT)
        self.assertGreaterEqual(len(rows), 1)

    def test_legacy_repository_only_for_historical_catalog(self):
        legacy = encoded({**index(), "repository": c.LEGACY_REPO})
        self.assertEqual(c.parse_index(legacy, catalog_version="0.1.0"), index()["skills"])
        for version in (None, "0.1.1", "1.0.0"):
            with self.subTest(version=version), self.assertRaises(c.CatalogError):
                c.parse_index(legacy, catalog_version=version)

    def test_invalid_index(self):
        for change in ({"schema_version": True}, {"repository": "different/repo"},
                       {"skills": []}, {"extra": 1}):
            with self.subTest(change=change), self.assertRaises(c.CatalogError):
                c.parse_index(encoded({**index(), **change}))
        for change in ({"id": "../alpha"}, {"path": "skills/beta"}, {"version": "0.00.1"},
                       {"ref": "refs/heads/main"}, {"ref": "refs/tags/beta/v0.0.1"}):
            obj = index()
            obj["skills"][0].update(change)
            with self.subTest(change=change), self.assertRaises(c.CatalogError):
                c.parse_index(encoded(obj))
        obj = index()
        obj["skills"] *= 2
        with self.assertRaises(c.CatalogError):
            c.parse_index(encoded(obj))
        with self.assertRaises(c.CatalogError):
            c.parse_index(b'{"schema_version":1,"schema_version":1}')

    def test_source_version_and_extra_skill(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            (root / "skills/alpha").mkdir(parents=True)
            (root / "CATALOG.json").write_bytes(encoded(index()))
            (root / "VERSION").write_text("0.0.99")
            (root / "skills/alpha/SKILL.md").write_text("fixture")
            version = root / "skills/alpha/VERSION"
            version.write_text("0.0.2")
            self.assertEqual(c.check_source(root), index()["skills"])
            version.write_text("0.0.0")
            with self.assertRaisesRegex(c.CatalogError, "CATALOG_SOURCE_VERSION"):
                c.check_source(root)
            version.write_text("0.0.1")
            self.assertEqual(c.check_source(root), index()["skills"])
            (root / "skills/beta").mkdir()
            with self.assertRaisesRegex(c.CatalogError, "SKILL_SET"):
                c.check_source(root)

    def test_latest_numeric_not_lexical(self):
        refs = [{"ref": "refs/tags/" + name} for name in
                ("v0.0.9", "v0.0.100", "v0.0.99", "v0.1.0", "alpha/v9.9.9", "v9.0.0-rc")]
        self.assertEqual(c.select_tag(refs), "0.1.0")
        self.assertEqual(c.select_tag(refs[:3]), "0.0.100")
        with self.assertRaises(c.CatalogError):
            c.select_tag(refs[:1] * 2)

    def fixture(self):
        api = {}
        def blob(raw):
            sha = hashlib.sha1(("blob %d\0" % len(raw)).encode() + raw).hexdigest()
            api["git/blobs/" + sha] = {"sha": sha, "encoding": "base64", "size": len(raw),
                                      "content": base64.b64encode(raw).decode()}
            return sha
        def row(name, sha, kind="blob"):
            return {"path": name, "sha": sha, "type": kind,
                    "mode": "100644" if kind == "blob" else "040000"}
        def tree(sha, rows):
            api["git/trees/" + sha] = {"sha": sha, "truncated": False, "tree": rows}
        def tag(name, sha, commit):
            api["git/ref/tags/" + name] = {"ref": "refs/tags/" + name,
                                            "object": {"type": "tag", "sha": sha}}
            api["git/tags/" + sha] = {"sha": sha, "tag": name, "message": "fixture",
                                     "object": {"type": "commit", "sha": commit}}
        api["git/matching-refs/tags/v"] = [{"ref": "refs/tags/v0.0.99"}]
        tag("v0.0.99", "a"*40, "b"*40)
        tag("alpha/v0.0.1", "c"*40, "d"*40)
        api["git/commits/"+"b"*40] = {"sha": "b"*40, "tree": {"sha": "e"*40}}
        api["git/commits/"+"d"*40] = {"sha": "d"*40, "tree": {"sha": "f"*40}}
        tree("e"*40, [row("VERSION", blob(b"0.0.99\n")),
                      row("CATALOG.json", blob(encoded(index()))), row("skills", "1"*40, "tree")])
        tree("f"*40, [row("skills", "2"*40, "tree")])
        tree("1"*40, [row("alpha", "3"*40, "tree")])
        tree("2"*40, [row("alpha", "3"*40, "tree")])
        tree("3"*40, [row("VERSION", blob(b"0.0.1\n")), row("SKILL.md", blob(b"fixture"))])
        return api

    def test_exact_tag_and_tree(self):
        api = self.fixture()
        result = c.resolve(api.__getitem__, all_skills=True, operation="update")
        self.assertEqual(result["catalog_commit"], "b"*40)
        self.assertEqual(result["skills"][0]["tree"], "3"*40)
        self.assertEqual(result["skills"][0]["commit"], "d"*40)
        self.assertFalse(result["install_authorized"])
        self.assertEqual(result["local_state"], "NOT_VERIFIED")
        self.assertEqual(c.resolve(api.__getitem__, "0.0.99", all_skills=True, operation="update")["api_calls"], result["api_calls"]-2)

    def test_quality_card_accepts_resolver_contract(self):
        import skill_quality_card as q
        api = self.fixture()
        result = c.resolve(api.__getitem__, "0.0.99", skills=["alpha"], operation="install")
        described = q.describe(result, skill="alpha", skill_version="0.0.1",
                               catalog_version="0.0.99", context_sha256="0" * 64)
        self.assertEqual(described["subject"]["skill"]["tree"], result["skills"][0]["tree"])
        self.assertEqual(described["subject"]["catalog_commit"], result["catalog_commit"])
        self.assertEqual(described["pin_verification"], "NOT_VERIFIED")
        self.assertFalse(described["install_authorized"])

    def test_ref_annotation_and_direct_target_required(self):
        for path, replacement in (
            ("git/ref/tags/v0.0.99", {"ref": "refs/tags/v0.0.99", "object": {"type": "commit", "sha": "b"*40}}),
            ("git/tags/"+"a"*40, {"sha": "a"*40, "tag": "v0.0.99", "message": "fixture",
                                  "object": {"type": "tag", "sha": "c"*40}})):
            api = self.fixture()
            api[path] = replacement
            with self.assertRaises(c.CatalogError):
                c.resolve(api.__getitem__, all_skills=True, operation="update")

    def test_truncated_or_mismatched_tree(self):
        api = self.fixture()
        api["git/trees/"+"2"*40]["truncated"] = True
        with self.assertRaisesRegex(c.CatalogError, "TREE"):
            c.resolve(api.__getitem__, all_skills=True, operation="update")
        api = self.fixture()
        api["git/trees/"+"2"*40]["tree"][0]["sha"] = "4"*40
        with self.assertRaisesRegex(c.CatalogError, "SKILL_TREE_MISMATCH"):
            c.resolve(api.__getitem__, all_skills=True, operation="update")

    def test_blob_corruption(self):
        api = self.fixture()
        path = next(k for k in api if k.startswith("git/blobs/"))
        api[path]["content"] = base64.b64encode(b"0.0.98\n").decode()
        with self.assertRaisesRegex(c.CatalogError, "BLOB_HASH"):
            c.resolve(api.__getitem__, all_skills=True, operation="update")

    def test_no_fallback_to_main_or_older_tag(self):
        api = self.fixture()
        api["git/matching-refs/tags/v"].append({"ref": "refs/tags/v0.1.0"})
        calls = []
        def get(path):
            calls.append(path)
            if path not in api:
                raise c.CatalogError("API_FAILED")
            return api[path]
        with self.assertRaisesRegex(c.CatalogError, "API_FAILED"):
            c.resolve(get, all_skills=True, operation="update")
        self.assertEqual(calls, ["git/matching-refs/tags/v", "git/ref/tags/v0.1.0"])

    def test_persistent_ref_move_and_new_catalog_tag_blocked(self):
        for target in ("git/ref/tags/alpha/v0.0.1", "git/matching-refs/tags/v"):
            api = self.fixture()
            hits = 0
            def get(path):
                nonlocal hits
                if path == target:
                    hits += 1
                    if hits == 2:
                        if target.endswith("/v"):
                            return [*api[path], {"ref": "refs/tags/v0.1.0"}]
                        return {**api[path], "object": {"type": "tag", "sha": "9"*40}}
                return api[path]
            with self.subTest(target=target), self.assertRaisesRegex(c.CatalogError, "CHANGED"):
                c.resolve(get, all_skills=True, operation="update")

    def two_skills(self):
        api = self.fixture()
        original = index()
        original["skills"].append({"id": "beta", "path": "skills/beta", "version": "0.0.1",
                                   "ref": "refs/tags/beta/v0.0.1"})
        raw = encoded(original)
        sha = hashlib.sha1(("blob %d\0" % len(raw)).encode() + raw).hexdigest()
        api["git/blobs/" + sha] = {"sha": sha, "encoding": "base64", "size": len(raw),
                                  "content": base64.b64encode(raw).decode()}
        api["git/trees/"+"e"*40]["tree"][1]["sha"] = sha
        # Both skills happen to share the same commit but distinct tree paths.
        for tree in ("1"*40, "2"*40):
            api["git/trees/"+tree]["tree"].append({"path": "beta", "sha": "5"*40,
                                                     "type": "tree", "mode": "040000"})
        api["git/trees/"+"5"*40] = {"sha": "5"*40, "truncated": False,
                                    "tree": api["git/trees/"+"3"*40]["tree"]}
        api["git/ref/tags/beta/v0.0.1"] = {"ref": "refs/tags/beta/v0.0.1",
                                             "object": {"type": "tag", "sha": "6"*40}}
        api["git/tags/"+"6"*40] = {"sha": "6"*40, "tag": "beta/v0.0.1", "message": "fixture",
                                      "object": {"type": "commit", "sha": "d"*40}}
        return api

    def test_explicit_single_never_resolves_other_pin(self):
        api = self.two_skills()
        calls = []
        def get(path):
            calls.append(path)
            if "beta" in path or path.endswith("6"*40) or path.endswith("5"*40):
                raise AssertionError("unselected pin or subtree requested")
            return api[path]
        got = c.resolve(get, skills=["alpha"], operation="install")
        self.assertEqual([r["id"] for r in got["skills"]], ["alpha"])
        self.assertEqual((got["operation"], got["selection"]), ("install", "EXPLICIT"))
        self.assertEqual((got["selected_count"], got["unselected_count"]), (1, 1))
        self.assertFalse(got["install_authorized"])
        self.assertEqual(got["api_calls"], len(calls))
        self.assertLess(len(calls), c.resolve(api.__getitem__, all_skills=True,
                                             operation="install")["api_calls"])

    def test_multiple_and_all_resolve_deterministically(self):
        api = self.two_skills()
        subset = c.resolve(api.__getitem__, skills=["beta", "alpha"], operation="update")
        whole = c.resolve(api.__getitem__, all_skills=True, operation="update")
        self.assertEqual(subset["skills"], whole["skills"])
        self.assertEqual([r["id"] for r in subset["skills"]], ["alpha", "beta"])
        self.assertEqual((whole["selection"], whole["selected_count"], whole["unselected_count"]),
                         ("ALL", 2, 0))
        self.assertEqual(subset["operation"], "update")

    def test_bad_selection_or_operation_refused_before_network(self):
        for args in ({}, {"all_skills": True, "skills": ["alpha"]},
                     {"skills": ["alpha", "alpha"]}, {"skills": ["../alpha"]},
                     {"skills": ["Alpha"]}, {"skills": "alpha"}, {"skills": [None]},
                     {"all_skills": 1}, {"all_skills": True, "requested": "bad"}):
            with self.subTest(args=args), self.assertRaises(c.CatalogError):
                c.resolve(lambda _: self.fail("network called"), operation="install", **args)
        with self.assertRaisesRegex(c.CatalogError, "OPERATION"):
            c.resolve(lambda _: self.fail("network called"), all_skills=True, operation="remove")

    def test_unknown_selection_refused_before_any_skill_pin(self):
        api = self.two_skills()
        calls = []
        def get(path):
            calls.append(path)
            return api[path]
        with self.assertRaisesRegex(c.CatalogError, "UNKNOWN_SKILL"):
            c.resolve(get, skills=["alpha", "missing"], operation="update")
        self.assertFalse(any("ref/tags/alpha/" in p or "ref/tags/beta/" in p for p in calls))

    def test_broken_unselected_pin_does_not_block_selected(self):
        api = self.two_skills()
        del api["git/ref/tags/beta/v0.0.1"]
        self.assertEqual(c.resolve(api.__getitem__, skills=["alpha"], operation="update")["selected_count"], 1)
        with self.assertRaises(KeyError):
            c.resolve(api.__getitem__, all_skills=True, operation="update")

    def historical_fixture(self):
        api = self.fixture()
        root = api["git/trees/" + "e" * 40]["tree"]
        root[:] = [row for row in root if row["path"] != "CATALOG.json"]
        api["git/tags/" + "c" * 40]["object"]["sha"] = "b" * 40
        return api

    def observe_history(self, api, **kwargs):
        options = {"skill": "alpha", "skill_version": "0.0.1",
                   "anchor_version": "0.0.99", "recorded_tree": "3" * 40}
        options.update(kwargs)
        return c.observe_historical_pin(api.__getitem__, **options)

    def test_historical_pin_observation_has_no_catalog_or_apply_authority(self):
        got = self.observe_history(self.historical_fixture())
        self.assertEqual(got["status"], "HISTORICAL_PIN_OBSERVED")
        self.assertEqual(got["historical_anchor"]["commit"], "b" * 40)
        self.assertEqual(got["skill"]["tree"], "3" * 40)
        self.assertFalse(got["install_authorized"])
        self.assertFalse(got["apply_authorized"])
        self.assertEqual(got["raw_tree_bytes"], "NOT_VERIFIED")
        self.assertEqual(got["local_state"], "NOT_VERIFIED")
        self.assertNotIn("catalog_ref", got)
        import profile_plan
        with self.assertRaises(c.CatalogError):
            profile_plan.read_resolution(encoded(got))

    def test_historical_pin_rejects_index_present(self):
        api = self.fixture()
        api["git/tags/" + "c" * 40]["object"]["sha"] = "b" * 40
        with self.assertRaisesRegex(c.CatalogError, "HISTORY_USE_CATALOG_RESOLVER"):
            self.observe_history(api)

    def test_historical_pin_requires_same_anchored_commit(self):
        api = self.historical_fixture()
        api["git/tags/" + "c" * 40]["object"]["sha"] = "d" * 40
        with self.assertRaisesRegex(c.CatalogError, "HISTORY_ANCHOR_COMMIT"):
            self.observe_history(api)

    def test_historical_pin_rejects_wrong_recorded_tree(self):
        with self.assertRaisesRegex(c.CatalogError, "HISTORY_RECORDED_TREE_MISMATCH"):
            self.observe_history(self.historical_fixture(), recorded_tree="4" * 40)

    def test_historical_pin_rechecks_both_refs(self):
        for target in ("git/ref/tags/v0.0.99", "git/ref/tags/alpha/v0.0.1"):
            api = self.historical_fixture()
            seen = 0
            def get(path):
                nonlocal seen
                if path == target:
                    seen += 1
                    if seen == 2:
                        return {**api[path], "object": {"type": "tag", "sha": "9" * 40}}
                return api[path]
            with self.subTest(target=target), self.assertRaisesRegex(c.CatalogError, "CATALOG_REF_CHANGED"):
                c.observe_historical_pin(get, skill="alpha", skill_version="0.0.1",
                                         anchor_version="0.0.99", recorded_tree="3" * 40)

    def test_historical_pin_validates_inputs_before_api(self):
        for change in ({"skill": "../alpha"}, {"skill_version": "main"},
                       {"anchor_version": "bad"}, {"recorded_tree": "bad"}):
            with self.subTest(change=change), self.assertRaises(c.CatalogError):
                self.observe_history({}, **change)

    def test_normal_resolver_never_falls_back_to_history(self):
        with self.assertRaisesRegex(c.CatalogError, "CATALOG_TREE_ENTRY"):
            c.resolve(self.historical_fixture().__getitem__, "0.0.99",
                      skills=["alpha"], operation="update")

    def test_historical_pin_checks_both_version_blobs(self):
        for tree_sha, expected in (("e" * 40, "HISTORY_ROOT_VERSION"),
                                   ("3" * 40, "HISTORY_SKILL_VERSION")):
            api = self.historical_fixture()
            rows = api["git/trees/" + tree_sha]["tree"]
            raw = b"0.0.8\n"
            sha = hashlib.sha1(("blob %d\0" % len(raw)).encode() + raw).hexdigest()
            api["git/blobs/" + sha] = {"sha": sha, "encoding": "base64",
                                       "size": len(raw), "content": base64.b64encode(raw).decode()}
            next(row for row in rows if row["path"] == "VERSION")["sha"] = sha
            with self.subTest(tree=tree_sha), self.assertRaisesRegex(c.CatalogError, expected):
                self.observe_history(api)


    def floating_fixture(self):
        api = self.fixture()
        anchor, head = "b" * 40, "9" * 40
        api[""] = {"id": int(c.REPO_ID), "full_name": c.REPO}
        api["git/ref/heads/main"] = {"ref": "refs/heads/main",
                                     "object": {"type": "commit", "sha": head}}
        api["compare/" + anchor + "..." + head + "?per_page=1"] = {
            "status": "ahead", "ahead_by": 4, "behind_by": 0,
            "base_commit": {"sha": anchor}, "merge_base_commit": {"sha": anchor}}
        return api

    def observe_floating(self, api, **kwargs):
        options = {"skill": "alpha", "skill_version": "0.0.1",
                   "anchor_version": "0.0.99", "recorded_tree": "3" * 40,
                   "observed_ref": "main"}
        options.update(kwargs)
        return c.observe_floating_main(api.__getitem__, **options)

    def test_floating_uses_historical_tree_not_current_main(self):
        api = self.floating_fixture()
        got = self.observe_floating(api)
        self.assertEqual(got["status"], "HISTORICAL_FLOATING_TREE_OBSERVED")
        self.assertEqual(got["historical_anchor"]["commit"], "b" * 40)
        self.assertEqual(got["observed_main_commit"], "9" * 40)
        self.assertEqual(got["skill"]["ref"], "main")
        self.assertEqual(got["install_commit"], "NOT_VERIFIED")
        self.assertFalse(got["apply_authorized"])
        import profile_plan
        with self.assertRaises(c.CatalogError):
            profile_plan.read_resolution(encoded(got))

    def test_floating_unknown_tree_blocks(self):
        with self.assertRaisesRegex(c.CatalogError, "FLOATING_RECORDED_TREE_MISMATCH"):
            self.observe_floating(self.floating_fixture(), recorded_tree="4" * 40)

    def test_floating_current_main_is_not_historical_witness(self):
        api = self.floating_fixture()
        api["git/ref/heads/main"]["object"]["sha"] = "b" * 40
        with self.assertRaisesRegex(c.CatalogError, "FLOATING_HISTORICAL_WITNESS_REQUIRED"):
            self.observe_floating(api)

    def test_floating_requires_exact_ancestor(self):
        for change in ({"status": "diverged"}, {"behind_by": 1},
                       {"merge_base_commit": {"sha": "8" * 40}},
                       {"base_commit": {"sha": "8" * 40}}, {"ahead_by": True}):
            api = self.floating_fixture()
            api["compare/" + "b" * 40 + "..." + "9" * 40 + "?per_page=1"].update(change)
            with self.subTest(change=change), self.assertRaisesRegex(
                    c.CatalogError, "FLOATING_WITNESS_NOT_ANCESTOR"):
                self.observe_floating(api)

    def test_floating_wrong_repository_blocks(self):
        api = self.floating_fixture()
        api[""]["id"] = 1
        with self.assertRaisesRegex(c.CatalogError, "UPDATE_CANONICAL_REPOSITORY"):
            self.observe_floating(api)

    def test_floating_rechecks_main(self):
        api = self.floating_fixture()
        count = 0

        def get(path):
            nonlocal count
            if path == "git/ref/heads/main":
                count += 1
                if count == 2:
                    return {**api[path], "object": {"type": "commit", "sha": "8" * 40}}
            return api[path]

        with self.assertRaisesRegex(c.CatalogError, "FLOATING_MAIN_CHANGED"):
            c.observe_floating_main(get, skill="alpha", skill_version="0.0.1",
                                    anchor_version="0.0.99", recorded_tree="3" * 40,
                                    observed_ref="refs/heads/main")

    def test_floating_invalid_ref_refused_before_network(self):
        with self.assertRaisesRegex(c.CatalogError, "FLOATING_OBSERVED_REF"):
            self.observe_floating({}, observed_ref="refs/tags/alpha/v0.0.1")
