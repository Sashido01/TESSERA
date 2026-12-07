"""Offline contract checks for restricted Semgrep invocation."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import check_integrated_semgrep as s
from check_official_local_install import InstallCheckError


class SemgrepAdapterTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name).resolve()
        self.rules = self.root / "rules.yaml"
        self.rules.touch()
        self.skill = self.root / "skills" / "alpha"
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").touch()
        self.prefix = ["scan", "--config", str(self.rules), *s.SUFFIX]
        self.flags = [x for name in ["tests", "test"] + sorted(s.DIRS) + sorted(s.FILES)
                      for x in ("--exclude", name)]

    def test_exact_contract(self):
        self.assertEqual(s.contract(self.prefix + self.flags + [str(self.skill)],
                                    self.root, self.rules), (self.skill, self.flags))
        self.assertEqual(s.contract(["--version"], self.root, self.rules), (None, []))

    def test_unknown_flags_config_or_root(self):
        for args in (self.prefix + ["--pro", str(self.skill)],
                     self.prefix + self.flags + [str(self.root)],
                     ["scan", "--config", "auto", *s.SUFFIX, *self.flags, str(self.skill)],
                     self.prefix + ["--exclude", "*"] + self.flags + [str(self.skill)]):
            with self.subTest(args=args), self.assertRaises(InstallCheckError):
                s.contract(args, self.root, self.rules)

    def test_result_preserves_findings_and_paths(self):
        finding = {"path": "/stage/input/probe.py", "check_id": "rule",
                   "extra": {"severity": "ERROR", "metadata": {"cwe": ["CWE-1"]}},
                   "start": {"line": 1}}
        raw = json.dumps({"errors": [], "results": [finding],
                          "paths": {"scanned": ["/stage/input/probe.py"]}}).encode()
        got = json.loads(s.remap(raw, self.skill, {"probe.py": b"x"}, 1))
        self.assertEqual(got["results"], [{**finding, "path": str(self.skill / "probe.py")}])

    def test_unknown_path_or_error_or_exit_mismatch(self):
        for doc, rc in (({"errors": [], "results": [], "paths": {"scanned": ["/outside"]}}, 0),
                        ({"errors": [{}], "results": [], "paths": {"scanned": []}}, 0),
                        ({"errors": [], "results": [], "paths": {"scanned": []}}, 1)):
            with self.assertRaises(InstallCheckError):
                s.remap(json.dumps(doc).encode(), self.skill, {"probe.py": b"x"}, rc)

    def test_docker_boundary(self):
        args = s.docker_args("fixture", self.root / "stage", self.root / "packages", ["--version"])
        for flag in ("--network=none", "--read-only", "--cap-drop=ALL",
                     "--user=65534:65534", "--memory=1g", "--pids-limit=64",
                     "--pull=never", "--security-opt=no-new-privileges=true"):
            self.assertIn(flag, args)
        self.assertEqual(args.count("--mount"), 2)
        self.assertTrue(all(args[i+1].endswith(",readonly")
                            for i, a in enumerate(args) if a == "--mount"))
