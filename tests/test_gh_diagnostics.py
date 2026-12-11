"""Redacted native GitHub CLI failure classification, not live HTTP proof."""
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import catalog_index as c
from check_official_local_install import run_command, InstallCheckError


class GhDiagnosticTests(unittest.TestCase):
    def result(self, stderr, status=1):
        return subprocess.CompletedProcess(["private-path"], status, stdout=b"private-fixture",
                                           stderr=stderr)

    def test_http_reported_status_only(self):
        for status in (401, 403, 404, 429, 500, 503):
            with self.subTest(status=status):
                for stderr in (f"gh: private-fixture (HTTP {status})",
                               f"HTTP {status}: private-fixture".encode()):
                    self.assertEqual(c.gh_failure_code("CATALOG_API_FAILED", self.result(stderr)),
                                     f"CATALOG_API_FAILED_HTTP_REPORTED_{status}")

    def test_ambiguous_malformed_or_oversized_is_unclassified(self):
        for stderr in (b"secret fixture", b"gh: (HTTP 200)", b"(HTTP 403) (HTTP 429)",
                       b"x" * 65537, None, "path HTTP 403 other"):
            self.assertEqual(c.gh_failure_code("REMOTE_INSTALL_TAG_FAILED", self.result(stderr)),
                             "REMOTE_INSTALL_TAG_FAILED_UNCLASSIFIED")

    def test_reported_native_install_phases_without_raw_output(self):
        for message, phase in (
            ("could not resolve version: private-ref", "REF"),
            ("gh: could not look up repository private-fixture: detail", "REPOSITORY"),
            ("could not fetch repository tree: private-fixture", "DISCOVERY"),
            ("could not read skill directory: private-fixture", "DISCOVERY"),
            ('failed to install skill "private-fixture": could not list skill files: detail', "TREE"),
            ('failed to install skill "private-fixture": could not fetch private-path: could not fetch blob: detail', "BLOB"),
            ("could not fetch latest release: private-detail", "REF"),
            ('failed to install skill "private-fixture": could not inject metadata: detail', "METADATA"),
            ('failed to install skill "private-fixture": could not write private-path: detail', "FILESYSTEM"),
        ):
            with self.subTest(phase=phase):
                self.assertEqual(c.gh_failure_code("REMOTE_INSTALL_TAG_FAILED",
                                                   self.result(message.encode())),
                                 "REMOTE_INSTALL_TAG_FAILED_PHASE_REPORTED_" + phase)

    def test_http_marker_precedes_phase_and_ambiguity_fails_closed(self):
        self.assertEqual(c.gh_failure_code("REMOTE_INSTALL_TAG_FAILED",
                         self.result("could not resolve version: detail (HTTP 403)")),
                         "REMOTE_INSTALL_TAG_FAILED_HTTP_REPORTED_403")
        for text in ("could not resolve version: detail\ncould not look up repository x: detail",
                     "could not resolve version: detail (HTTP 403) (HTTP 429)",
                     "prefix could not resolve version: detail",
                     "could not fetch arbitrary private-data: detail",
                     'failed to install skill "x": unrelated private-fixture'):
            self.assertEqual(c.gh_failure_code("REMOTE_INSTALL_TAG_FAILED", self.result(text)),
                             "REMOTE_INSTALL_TAG_FAILED_UNCLASSIFIED")

    def test_success_missing_expected_output_is_not_http_failure(self):
        self.assertEqual(c.gh_failure_code("UPDATE_NATIVE_APPLY_FAILED",
                         self.result("gh: (HTTP 403)", 0)),
                         "UPDATE_NATIVE_APPLY_FAILED_EXPECTED_OUTPUT")

    def test_transport_returns_only_fixed_failure_code(self):
        with mock.patch.object(c.subprocess, "run",
                               return_value=self.result(b"gh: private-fixture (HTTP 429)")):
            with self.assertRaisesRegex(c.CatalogError, "^CATALOG_API_FAILED_HTTP_REPORTED_429$"):
                c.gh_transport(pathlib.Path(sys.executable).absolute())("")

    def test_transport_timeout_and_launch_failure(self):
        for exc, suffix in ((subprocess.TimeoutExpired(["private-path"], 20), "TIMEOUT"),
                            (OSError("private-path"), "PROCESS_UNAVAILABLE")):
            with mock.patch.object(c.subprocess, "run", side_effect=exc):
                with self.assertRaisesRegex(c.CatalogError, "^CATALOG_API_FAILED_" + suffix + "$"):
                    c.gh_transport(pathlib.Path(sys.executable).absolute())("")

    def test_native_command_timeout_is_distinct(self):
        with tempfile.TemporaryDirectory() as folder:
            runner = mock.Mock(side_effect=subprocess.TimeoutExpired(["private-path"], 60))
            with self.assertRaisesRegex(InstallCheckError, "^INSTALL_PROCESS_UNAVAILABLE_TIMEOUT$"):
                run_command(runner, ["private-path"], cwd=pathlib.Path(folder), env={})

    def test_invalid_base_cannot_echo_arbitrary_text(self):
        with self.assertRaisesRegex(c.CatalogError, "^CATALOG_DIAGNOSTIC_CODE$"):
            c.gh_failure_code("private/path", self.result(b""))


if __name__ == "__main__":
    unittest.main()
