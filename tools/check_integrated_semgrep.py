"""Restricted adapter for the pinned NVIDIA Semgrep scan contract."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import uuid

from check_docker_preflight import IMAGE
from check_integrated_gitleaks import exact, read_file, snapshot, invoke, MAX_OUTPUT
from check_nvidia_tier1 import NAME, require
from check_skillspector_container import file_digest
from check_nvidia_full_tier1 import SEMGREP_VERSION, semgrep_rules_ok

DEADLINE = 95
DIRS = {".evals", ".git", ".results", ".venv", ".versions", "__pycache__",
        "evals", "node_modules", "results", "versions"}
FILES = {"BENCHMARK.md", "skill-card.md", "skill.oms.sig"}
TARGET = "/stage/input"
SUFFIX = ["--json", "--quiet", "--metrics", "off", "--disable-version-check",
          "--no-rewrite-rule-ids", "--error"]


def package_root(cli):
    require(cli.name == "semgrep" and cli.parent.name == "bin", "SEMGREP_CLI")
    root = cli.parent.parent / "lib" / ("python%d.%d" % sys.version_info[:2]) / "site-packages"
    return exact(root)


def packages(root):
    exact(root)
    versions = {}
    for dist in importlib.metadata.distributions(path=[str(root)]):
        name = re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()
        require(name not in versions, "SEMGREP_PACKAGE_DUPLICATE")
        versions[name] = dist.version
    # The CI installs the whole upstream hashed lock and runs pip check first.
    require(versions.get("semgrep") == SEMGREP_VERSION
            and versions.get("mcp") == "1.29.0"
            and versions.get("opentelemetry-api") == "1.37.0"
            and versions.get("wcmatch") == "8.5.2", "SEMGREP_PACKAGE_VERSION")
    entries, count, total = [], 0, 0
    for base, dirs, names in os.walk(root, followlinks=False):
        for name in sorted(dirs):
            path = exact(pathlib.Path(base) / name)
            require(path.is_dir(), "SEMGREP_PACKAGE_DIR")
            entries.append([path.relative_to(root).as_posix(), "dir"])
        for name in sorted(names):
            path = pathlib.Path(base) / name
            size, digest = file_digest(path, 256 * 1024 * 1024)
            count += 1
            total += size
            require(count <= 30000 and total <= 1536 * 1024 * 1024,
                    "SEMGREP_PACKAGE_LIMIT")
            entries.append([path.relative_to(root).as_posix(), size, digest,
                            path.stat().st_mode])
    require(len(entries) <= 45000 and count > 0, "SEMGREP_PACKAGE_LIMIT")
    return hashlib.sha256(json.dumps(sorted(entries), separators=(",", ":")).encode()).hexdigest()


def contract(args, root, rules):
    exact(root)
    if args == ["--version"]:
        return None, []
    require(len(args) >= 11 and args[:3] == ["scan", "--config", str(rules)]
            and args[3:10] == SUFFIX, "SEMGREP_ARGUMENTS")
    target = exact(pathlib.Path(args[-1]))
    flags = args[10:-1]
    require(len(flags) % 2 == 0 and len(flags) <= 2 * (len(DIRS) + len(FILES) + 2)
            and all(flags[i] == "--exclude" for i in range(0, len(flags), 2)),
            "SEMGREP_EXCLUDES")
    if target == root / "semgrep-control" / "probe.py":
        require(not flags and target.is_file(), "SEMGREP_CONTROL_TARGET")
        return target, []
    require(target.is_dir() and target.parent == root / "skills"
            and NAME.fullmatch(target.name) and (target / "SKILL.md").is_file(),
            "SEMGREP_ROOT")
    excludes = flags[1::2]
    base = sorted(DIRS) + sorted(FILES)
    require(excludes in (base, ["tests", "test"] + base), "SEMGREP_EXCLUDES")
    return target, flags


def remap(raw, target, files, rc):
    require(rc in (0, 1) and 0 < len(raw) < MAX_OUTPUT, "SEMGREP_EXIT")
    doc = json.loads(raw)
    require(isinstance(doc, dict) and doc.get("errors") == []
            and isinstance(doc.get("results"), list) and bool(doc["results"]) == bool(rc)
            and isinstance(doc.get("paths"), dict)
            and isinstance(doc["paths"].get("scanned"), list), "SEMGREP_REPORT")

    def mapped(value):
        require(isinstance(value, str), "SEMGREP_REPORT_PATH")
        if value.startswith(TARGET + "/"):
            name = value[len(TARGET)+1:]
        else:
            name = value.removeprefix("./")
        require(name in files, "SEMGREP_REPORT_PATH")
        return str(target / name) if target.is_dir() else str(target)

    scanned = [mapped(p) for p in doc["paths"]["scanned"]]
    require(len(scanned) == len(set(scanned)), "SEMGREP_REPORT_PATH")
    results = []
    for finding in doc["results"]:
        require(isinstance(finding, dict), "SEMGREP_FINDING")
        path = mapped(finding.get("path"))
        require(path in scanned, "SEMGREP_FINDING_PATH")
        results.append({**finding, "path": path})
    # Preserve all findings and their metadata. No source lines are logged.
    return json.dumps({"errors": [], "results": results, "paths": {"scanned": scanned}},
                      ensure_ascii=True).encode("ascii") + b"\n"


def docker_args(name, stage, package_dir, args):
    require(all(p.is_absolute() and "," not in str(p) and "\n" not in str(p)
                for p in (stage, package_dir)) and stage != package_dir
            and stage not in package_dir.parents and package_dir not in stage.parents,
            "SEMGREP_MOUNT")
    return ["create", "--name", name, "--pull=never", "--platform=linux/amd64",
            "--log-driver=none", "--network=none", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges=true", "--user=65534:65534", "--ipc=private",
            "--memory=1g", "--memory-swap=1g", "--cpus=2", "--pids-limit=64",
            "--ulimit=core=0:0", "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777",
            "--env=HOME=/tmp", "--env=XDG_CACHE_HOME=/tmp", "--env=CI=true",
            "--env=SEMGREP_SEND_METRICS=off", "--env=SEMGREP_ENABLE_VERSION_CHECK=0",
            "--env=PATH=/stage/bin:/usr/local/bin:/usr/bin:/bin",
            "--mount", f"type=bind,source={stage},target=/stage,readonly",
            "--mount", f"type=bind,source={package_dir},target=/packages,readonly",
            "--workdir", TARGET, "--entrypoint=/stage/bin/semgrep", IMAGE, *args]


def run_container(stage, home, package_dir, args):
    name = "tessera-integrated-semgrep-" + uuid.uuid4().hex
    start = time.monotonic()
    created = False
    try:
        rc, _ = invoke(docker_args(name, stage, package_dir, args), home, 15)
        require(rc == 0, "SEMGREP_CREATE")
        created = True
        remaining = DEADLINE - (time.monotonic() - start)
        require(remaining > 0, "SEMGREP_TIMEOUT")
        return invoke(["start", "--attach", name], home, remaining)
    finally:
        rc, _ = invoke(["rm", "--force", name], home, 10)
        if rc != 0:
            check, listing = invoke(["ps", "-a", "--filter", "name=^/" + name + "$",
                                      "--format", "{{.Names}}"], home, 5)
            require(not created and check == 0 and not listing.strip(), "SEMGREP_CLEANUP")


def accept(args, root, package_dir, rules):
    require(sys.platform == "linux" and os.getuid() != 0, "SEMGREP_RUNNER")
    target, flags = contract(args, root, rules)
    exact(package_dir)
    raw_rules = read_file(rules, 16384)
    semgrep_rules_ok(raw_rules)
    files, dirs = ({}, set()) if target is None else (
        snapshot(target) if target.is_dir() else ({target.name: read_file(target, 16384)}, set()))
    with tempfile.TemporaryDirectory(prefix="tessera-semgrep-", dir=root) as folder:
        home = pathlib.Path(folder)
        stage = home / "stage"
        stage.mkdir(mode=0o755)
        dest = stage / "input"
        dest.mkdir(mode=0o755)
        bin_dir = stage / "bin"
        bin_dir.mkdir(mode=0o755)
        # The wheel's actual console entry points, including the native CLI's
        # normal fallback to pysemgrep; no new scanner or changed rules.
        for name, module in (("semgrep", "entrypoint"), ("pysemgrep", "pysemgrep")):
            launcher = bin_dir / name
            launcher.write_text("#!/usr/local/bin/python3 -ISB\nimport sys\n"
                                "sys.path.insert(0, '/packages')\n"
                                "from semgrep.console_scripts." + module + " import main\nmain()\n",
                                encoding="ascii")
            launcher.chmod(0o555)
        for rel in sorted(dirs):
            (dest / rel).mkdir(mode=0o755)
        for rel, data in files.items():
            (dest / rel).write_bytes(data)
            (dest / rel).chmod(0o444)
        (stage / "rules.yaml").write_bytes(raw_rules)
        translated = ["--version"] if target is None else [
            "scan", "--config", "/stage/rules.yaml", *SUFFIX, *flags,
            TARGET if target.is_dir() else TARGET + "/" + target.name]
        rc, raw = run_container(stage, home, package_dir, translated)
        if target is None:
            require(rc == 0 and raw.strip() == SEMGREP_VERSION.encode(), "SEMGREP_VERSION")
            return rc, raw
        output = remap(raw, target, files, rc)
        require(snapshot(dest) == (files, dirs)
                and (snapshot(target) == (files, dirs) if target.is_dir()
                     else read_file(target, 16384) == files[target.name])
                and read_file(rules, 16384) == raw_rules, "SEMGREP_SOURCE_MUTATED")
    if target.is_dir():
        receipt = root / "semgrep-receipts" / (target.name + "-" + uuid.uuid4().hex)
        with receipt.open("x", encoding="ascii") as stream:
            json.dump({"source_files": len(files), "result_sha256": hashlib.sha256(output).hexdigest(),
                       "status": "DOCKER_RESTRICTED_SNAPSHOT"}, stream, sort_keys=True)
    return rc, output


def main(args, root, package_dir, rules):
    try:
        rc, raw = accept(args, pathlib.Path(root), pathlib.Path(package_dir), pathlib.Path(rules))
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        print("BLOCKED: INTEGRATED_SEMGREP_FAILED", file=sys.stderr)
        return 2
    sys.stdout.buffer.write(raw)
    return rc
