#!/usr/bin/env python3
"""Безопасно создаёт или проверяет обязательный аннотированный тег релиза."""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import stat
import subprocess
import sys

VERSION = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.0$")
PREFIX = re.compile(r"^(?:[a-z0-9]+(?:-[a-z0-9]+)*/)*$")
GIT_TIMEOUT = 60
MAX_GIT_OUTPUT = 1024 * 1024


class TagError(ValueError):
    """Невозможность создать или подтвердить корректный релизный тег."""


# An explicit repository argument must not be redirected by inherited Git context.
GIT_CONTEXT = frozenset({
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_NAMESPACE", "GIT_GRAFT_FILE", "GIT_SHALLOW_FILE",
    "GIT_REPLACE_REF_BASE", "GIT_IMPLICIT_WORK_TREE", "GIT_PREFIX",
    "GIT_INTERNAL_SUPER_PREFIX", "GIT_CONFIG", "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_GLOBAL",
    "GIT_CONFIG_NOSYSTEM", "GIT_EXEC_PATH",
    "GIT_ALLOW_PROTOCOL", "GIT_PROTOCOL_FROM_USER", "GIT_NO_LAZY_FETCH",
    "GIT_TERMINAL_PROMPT", "GIT_OPTIONAL_LOCKS",
})


# Forward only explicit process, identity and local signing context.
# Reject indexed Git configuration overrides even if the count is missing.
CHILD_ENV_KEYS = (
    "PATH", "HOME", "XDG_CONFIG_HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "SystemRoot",
    "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA",
    "LANG", "LC_ALL", "LC_CTYPE", "LC_MESSAGES", "TZ", "TERM",
    "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_AUTHOR_DATE",
    "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "GIT_COMMITTER_DATE",
    "GNUPGHOME", "GPG_TTY", "SSH_AUTH_SOCK",
)


# GIT_PAGER is irrelevant to explicitly noninteractive no-pager commands.
# The other allowed names are forwarded, not silently discarded.
GIT_ALLOWED = frozenset(k for k in CHILD_ENV_KEYS if k.startswith("GIT_")) | {"GIT_PAGER"}
LOCAL_GIT_DEFAULTS = {
    "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "", "GIT_TERMINAL_PROMPT": "0",
}


INDEXED_CONFIG = re.compile(r"GIT_CONFIG_(KEY|VALUE)_([0-9]{1,6})\Z")
CONFIG_COUNT = re.compile(r"(?:0|[1-9][0-9]?)\Z")
MAX_CONFIG_PAIRS = 64


def indexed_config_overrides(env=None) -> dict[str, object]:
    """Classify indexed credential/network overrides without reading VALUE_n."""
    env = os.environ if env is None else env
    names = {"KEY": {}, "VALUE": {}}
    count_name = None
    malformed = False
    for name in env:
        upper = name.upper()
        if upper == "GIT_CONFIG_COUNT":
            if count_name is not None:
                malformed = True
            count_name = name
            continue
        match = INDEXED_CONFIG.fullmatch(upper)
        if match:
            kind, index_text = match.groups()
            index = int(index_text)
            if str(index) != index_text or index >= MAX_CONFIG_PAIRS:
                malformed = True
            elif index in names[kind]:
                malformed = True
            else:
                names[kind][index] = name
        elif upper.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")):
            malformed = True

    count_present = count_name is not None
    count = 0
    if count_present:
        count_text = env.get(count_name)
        if not isinstance(count_text, str) or not CONFIG_COUNT.fullmatch(count_text):
            malformed = True
        else:
            count = int(count_text)
            if count > MAX_CONFIG_PAIRS:
                malformed = True

    expected = set(range(count)) if count_present and not malformed else set()
    if malformed or names["KEY"].keys() != expected or names["VALUE"].keys() != expected:
        return {"isolatable": False, "count_present": count_present,
                "pair_count": None, "categories": {"credential": 0, "network": 0}}

    categories = {"credential": 0, "network": 0}
    for index in sorted(expected):
        # Read only KEY_n to classify it. VALUE_n is never retrieved.
        key_name = names["KEY"][index]
        label = env.get(key_name)
        if not isinstance(label, str) or not label or len(label) > 1024:
            return {"isolatable": False, "count_present": count_present,
                    "pair_count": None, "categories": {"credential": 0, "network": 0}}
        normalized = label.lower()
        if normalized.startswith("credential."):
            categories["credential"] += 1
        elif normalized.startswith(("url.", "http.", "https.")):
            categories["network"] += 1
        else:
            return {"isolatable": False, "count_present": count_present,
                    "pair_count": None, "categories": {"credential": 0, "network": 0}}

    return {"isolatable": True, "count_present": count_present,
            "pair_count": count, "categories": categories}


def blocking_context_names(*, isolate_indexed_config: bool = False) -> list[str]:
    """Report blockers; indexed credential/network config needs explicit local-only opt-in."""
    indexed = indexed_config_overrides()
    isolatable = bool(indexed["isolatable"] and indexed["pair_count"])
    isolation_needs_opt_in = False
    found = set()
    for key in os.environ:
        upper = key.upper()
        if upper in GIT_ALLOWED:
            continue
        if upper == "GIT_CONFIG_COUNT" or upper.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")):
            if isolatable:
                if isolate_indexed_config:
                    continue
                isolation_needs_opt_in = True
            elif indexed["isolatable"]:
                # GIT_CONFIG_COUNT=0 has no indexed override to discard.
                continue
            else:
                found.add("GIT_CONFIG_COUNT" if upper == "GIT_CONFIG_COUNT" else "GIT_CONFIG_INDEXED_OTHER")
        elif upper in GIT_CONTEXT:
            found.add(upper)
        elif upper.startswith("GIT_"):
            # Unknown names may encode policy or private data; never echo them.
            found.add("GIT_CONTEXT_OTHER")
    if isolation_needs_opt_in:
        found.add("GIT_CONFIG_ISOLATION_REQUIRES_OPT_IN")
    return sorted(found)


def indexed_config_names(env):
    return {key for key in env if key.upper() == "GIT_CONFIG_COUNT"
            or key.upper().startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_"))}


def scoped_git_config(repo, env=None):
    """Recognize only the selected root (and Codex's redundant root/* entry).

    Owner opt-in is required by the caller. Never infer ownership or sandbox
    provenance from these variables. Only read VALUE for the exact validated
    safe.directory keys; never print them. The child receives the narrower
    root-only entry. No inherited process environment is mutated.
    """
    env = os.environ if env is None else env
    names = indexed_config_names(env)
    if not names:
        return {}
    count = env.get("GIT_CONFIG_COUNT")
    if count not in ("1", "2"):
        raise TagError("GIT_SCOPED_CONFIG_UNSAFE")
    expected = {"GIT_CONFIG_COUNT"}
    for i in range(int(count)):
        expected.update((f"GIT_CONFIG_KEY_{i}", f"GIT_CONFIG_VALUE_{i}"))
    if names != expected or any(env.get(f"GIT_CONFIG_KEY_{i}") != "safe.directory"
                                for i in range(int(count))):
        raise TagError("GIT_SCOPED_CONFIG_UNSAFE")
    try:
        root = pathlib.Path(repo).resolve(strict=True)
        gitdir = root / ".git"
        info = gitdir.lstat()
        # Do not extend trust to a worktree pointer, symlink or junction.
        if (not root.is_dir() or root == root.parent or not stat.S_ISDIR(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & 0x400
                or gitdir.resolve(strict=True) != gitdir):
            raise TagError("GIT_SCOPED_ROOT_UNSAFE")
        canonical = root.as_posix()
        if (not canonical or canonical.startswith("//") or
                any(c in canonical for c in ("*", "?", "\x00", "\r", "\n"))):
            raise TagError("GIT_SCOPED_ROOT_UNSAFE")
        # No case folding, interpolation, parent traversal or unrelated scope.
        # Windows accepts both separators; POSIX backslash is a literal.
        values = [env.get(f"GIT_CONFIG_VALUE_{i}") for i in range(int(count))]
        if any(not isinstance(value, str) or len(value) > 4096 for value in values):
            raise TagError("GIT_SCOPED_CONFIG_UNSAFE")
        if os.name == "nt":
            values = [value.replace("\\", "/") for value in values]
        if values != ([canonical] if count == "1" else [canonical, canonical + "/*"]):
            raise TagError("GIT_SCOPED_CONFIG_UNSAFE")
    except (OSError, RuntimeError) as exc:
        raise TagError("GIT_SCOPED_ROOT_UNSAFE") from exc
    return {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory",
            "GIT_CONFIG_VALUE_0": canonical}


def child_environment(*, isolate_indexed_config: bool = False,
                      scoped_repo=None) -> dict[str, str]:
    if scoped_repo is not None and isolate_indexed_config:
        raise TagError("GIT_CONTEXT_OPT_IN_CONFLICT")
    scoped = {} if scoped_repo is None else scoped_git_config(scoped_repo)
    blockers = blocking_context_names(isolate_indexed_config=isolate_indexed_config)
    if scoped:
        blockers = [name for name in blockers if name not in
                    ("GIT_CONFIG_COUNT", "GIT_CONFIG_INDEXED_OTHER")]
    if blockers:
        reason = ("GIT_CONFIG_ISOLATION_REQUIRES_OPT_IN"
                  if "GIT_CONFIG_ISOLATION_REQUIRES_OPT_IN" in blockers else "GIT_CONTEXT_UNSAFE")
        raise TagError(f"RELEASE_NOT_TAGGED: {reason}: внешнее окружение Git может изменить выбранный репозиторий или конфигурацию")
    result = {}
    for key in CHILD_ENV_KEYS:
        value = os.getenv(key)
        if value is not None:
            result[key] = value
    result.update(LOCAL_GIT_DEFAULTS)
    result.update(scoped)
    return result


def git_executable(explicit_path: pathlib.Path | str | None) -> pathlib.Path:
    if explicit_path is None:
        raise TagError("GIT_EXECUTABLE_REQUIRED: укажите проверенный абсолютный путь через --git-executable")
    candidate = pathlib.Path(explicit_path)
    if not candidate.is_absolute():
        raise TagError("GIT_EXECUTABLE_NOT_ABSOLUTE")
    try:
        resolved = candidate.resolve(strict=True)
    except OSError as exc:
        raise TagError("GIT_EXECUTABLE_NOT_FOUND") from exc
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise TagError("GIT_EXECUTABLE_NOT_FOUND")
    if os.name == "nt" and resolved.suffix.lower() != ".exe":
        raise TagError("GIT_EXECUTABLE_NOT_EXE")
    return resolved


def git(repo: pathlib.Path, *args: str, check: bool = True,
        isolate_indexed_config: bool = False,
        allow_scoped_safe_directory: bool = False,
        git_executable_path: pathlib.Path | str | None = None) -> subprocess.CompletedProcess[str]:
    env = child_environment(isolate_indexed_config=isolate_indexed_config,
                            scoped_repo=repo if allow_scoped_safe_directory else None)
    try:
        executable = git_executable(git_executable_path)
        repository = repo.resolve(strict=True)
        if executable.is_relative_to(repository):
            raise TagError("GIT_EXECUTABLE_INSIDE_PROJECT")
        proc = subprocess.run(
            [str(executable), "--no-pager", "--no-replace-objects", "-C", str(repository), *args],
            text=True, encoding="utf-8", capture_output=True, check=False, env=env,
            shell=False, stdin=subprocess.DEVNULL, timeout=GIT_TIMEOUT,
        )
    except subprocess.TimeoutExpired as exc:
        raise TagError("GIT_TIMEOUT: проверьте состояние тега перед повторной операцией") from exc
    except (OSError, UnicodeError) as exc:
        raise TagError("GIT_EXECUTION_FAILED") from exc
    # Post-capture limit, not a bound on process memory or pipe output.
    if len(proc.stdout) + len(proc.stderr) > MAX_GIT_OUTPUT:
        raise TagError("GIT_OUTPUT_LIMIT")
    if check and proc.returncode:
        # Do not publish untrusted Git diagnostics, paths or signing-helper output.
        raise TagError("GIT_EXECUTION_FAILED")
    return proc


def name_for(version: str, prefix: str = "") -> str:
    match = VERSION.fullmatch(version)
    if match is None or (int(match.group(1)) == 0 and int(match.group(2)) == 0):
        raise TagError("Тег релиза требует версию вида 0.1.0 или 1.0.0 (PATCH равен нулю)")
    if not PREFIX.fullmatch(prefix):
        raise TagError("Недопустимый префикс; пример: microversion-release/")
    return f"{prefix}v{version}"


OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})\Z")


def head_commit(repo: pathlib.Path, expected_head: str | None = None,
                *, isolate_indexed_config: bool = False,
                allow_scoped_safe_directory: bool = False,
                git_executable_path: pathlib.Path | str | None = None) -> str:
    commit = git(repo, "rev-parse", "--verify", "HEAD^{commit}",
                 isolate_indexed_config=isolate_indexed_config,
                 allow_scoped_safe_directory=allow_scoped_safe_directory,
                 git_executable_path=git_executable_path).stdout.strip()
    if not OID.fullmatch(commit):
        raise TagError("RELEASE_NOT_TAGGED: некорректный SHA HEAD")
    if expected_head is not None and (
            not OID.fullmatch(expected_head) or expected_head != commit):
        raise TagError("RELEASE_NOT_TAGGED: HEAD не совпадает с проверенным коммитом")
    return commit


def verify(repo: pathlib.Path, version: str, prefix: str = "",
           *, expected_head: str | None = None, isolate_indexed_config: bool = False,
           allow_scoped_safe_directory: bool = False,
           git_executable_path: pathlib.Path | str | None = None) -> str:
    tag = name_for(version, prefix)
    repo = repo.resolve(strict=True)
    top = pathlib.Path(git(repo, "rev-parse", "--show-toplevel",
                           isolate_indexed_config=isolate_indexed_config,
                           allow_scoped_safe_directory=allow_scoped_safe_directory,
                           git_executable_path=git_executable_path).stdout.strip()).resolve()
    if top != repo:
        raise TagError("Укажите корень репозитория Git, а не вложенный каталог")
    commit = head_commit(repo, expected_head, isolate_indexed_config=isolate_indexed_config,
                         allow_scoped_safe_directory=allow_scoped_safe_directory,
                         git_executable_path=git_executable_path)
    ref = f"refs/tags/{tag}"
    obj = git(repo, "rev-parse", "--verify", ref, check=False,
              isolate_indexed_config=isolate_indexed_config,
              allow_scoped_safe_directory=allow_scoped_safe_directory,
              git_executable_path=git_executable_path)
    if obj.returncode != 0:
        raise TagError(f"RELEASE_NOT_TAGGED: отсутствует тег {tag}")
    oid = obj.stdout.strip()
    if not OID.fullmatch(oid):
        raise TagError("RELEASE_NOT_TAGGED: некорректный SHA тега")
    # Inspect a fixed object, not a ref that could change between reads.
    kind = git(repo, "cat-file", "-t", oid,
               isolate_indexed_config=isolate_indexed_config,
               allow_scoped_safe_directory=allow_scoped_safe_directory,
               git_executable_path=git_executable_path).stdout.strip()
    if kind != "tag":
        raise TagError(f"RELEASE_NOT_TAGGED: тег {tag} не аннотирован")
    annotated = git(repo, "cat-file", "-p", oid,
                    isolate_indexed_config=isolate_indexed_config,
                    allow_scoped_safe_directory=allow_scoped_safe_directory,
                    git_executable_path=git_executable_path).stdout
    header, separator, message = annotated.partition("\n\n")
    if not separator or not message.strip():
        raise TagError(f"RELEASE_NOT_TAGGED: у тега {tag} пустая аннотация")
    fields = header.splitlines()
    if fields[:3] != [f"object {commit}", "type commit", f"tag {tag}"]:
        raise TagError(f"RELEASE_NOT_TAGGED: {tag} указывает не на HEAD напрямую или имя объекта не совпадает")
    if (head_commit(repo, isolate_indexed_config=isolate_indexed_config,
                    allow_scoped_safe_directory=allow_scoped_safe_directory,
                    git_executable_path=git_executable_path) != commit or
            git(repo, "rev-parse", "--verify", ref,
                isolate_indexed_config=isolate_indexed_config,
                allow_scoped_safe_directory=allow_scoped_safe_directory,
                git_executable_path=git_executable_path).stdout.strip() != oid):
        raise TagError("RELEASE_NOT_TAGGED: HEAD или ссылка тега изменились во время проверки")
    return oid


def create(repo: pathlib.Path, version: str, message: str, prefix: str = "",
           *, expected_head: str | None = None, isolate_indexed_config: bool = False,
           allow_scoped_safe_directory: bool = False,
           git_executable_path: pathlib.Path | str | None = None) -> str:
    tag = name_for(version, prefix)
    if not message.strip() or len(message.strip()) < 12:
        raise TagError("Для аннотированного тега нужно осмысленное описание релиза")
    repo = repo.resolve(strict=True)
    top = pathlib.Path(git(repo, "rev-parse", "--show-toplevel",
                           isolate_indexed_config=isolate_indexed_config,
                           allow_scoped_safe_directory=allow_scoped_safe_directory,
                           git_executable_path=git_executable_path).stdout.strip()).resolve()
    if top != repo:
        raise TagError("Укажите корень репозитория Git")
    commit = head_commit(repo, expected_head, isolate_indexed_config=isolate_indexed_config,
                         allow_scoped_safe_directory=allow_scoped_safe_directory,
                         git_executable_path=git_executable_path)
    exists = git(repo, "rev-parse", "--verify", f"refs/tags/{tag}", check=False,
                 isolate_indexed_config=isolate_indexed_config,
                 allow_scoped_safe_directory=allow_scoped_safe_directory,
                 git_executable_path=git_executable_path)
    if exists.returncode == 0:
        return verify(repo, version, prefix, expected_head=commit,
                      isolate_indexed_config=isolate_indexed_config,
                      allow_scoped_safe_directory=allow_scoped_safe_directory,
                      git_executable_path=git_executable_path)
    # Explicit target prevents tagging a different HEAD if another writer moves it.
    git(repo, "tag", "-a", tag, "-m", message.strip(), commit,
        isolate_indexed_config=isolate_indexed_config,
        allow_scoped_safe_directory=allow_scoped_safe_directory,
        git_executable_path=git_executable_path)
    return verify(repo, version, prefix, expected_head=commit,
                  isolate_indexed_config=isolate_indexed_config,
                  allow_scoped_safe_directory=allow_scoped_safe_directory,
                  git_executable_path=git_executable_path)


def main() -> int:
    # Windows consoles can default to a legacy code page that cannot print the
    # Russian status messages below. Escape only unsupported characters so a
    # successful tag operation does not fail while reporting its result.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="backslashreplace")
            except (OSError, ValueError):
                pass
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    context_parser = sub.add_parser("context", help="Диагностика имён Git без чтения значений или запуска Git")
    context_parser.add_argument("--isolate-indexed-config-for-local-only", action="store_true",
                                 help="Явно подтвердить локальную операцию без indexed credential/network config")
    for action in ("verify", "create"):
        p = sub.add_parser(action)
        p.add_argument("version", help="Релизная версия, например 0.1.0")
        p.add_argument("--repo", type=pathlib.Path, required=True, help="Корень проекта")
        p.add_argument("--prefix", default="", help="Префикс для монорепозитория, например skill-name/")
        p.add_argument("--expected-head", help="Полный SHA ранее проверенного релизного коммита")
        p.add_argument("--isolate-indexed-config-for-local-only", action="store_true",
                       help="Явно изолировать indexed credential/network config только для локального Git")
        p.add_argument("--allow-scoped-safe-directory", action="store_true",
                       help="Явно подтвердить доверенный корень и точный inherited safe.directory")
        p.add_argument("--git-executable", type=pathlib.Path, required=True,
                       help="Явный абсолютный путь к предварительно проверенному Git executable вне проекта")
        if action == "create":
            p.add_argument("--message", required=True, help="Русская аннотация реального релиза")
    args = parser.parse_args()
    if args.command == "context":
        names = blocking_context_names(
            isolate_indexed_config=args.isolate_indexed_config_for_local_only)
        indexed = indexed_config_overrides()
        isolated = bool(args.isolate_indexed_config_for_local_only and indexed["isolatable"]
                        and indexed["count_present"] and indexed["pair_count"])
        status = ("GIT_CONTEXT_UNSAFE" if names else
                  "GIT_CONFIG_ISOLATED_FOR_LOCAL_ONLY" if isolated else
                  "NO_BLOCKING_CONTEXT_OBSERVED")
        print(json.dumps({
            "schema_version": 1,
            "context_status": status,
            "blocking_names": names,
            "isolated_config_pair_count": indexed["pair_count"],
            "isolated_config_categories": indexed["categories"],
            "configuration_values_read": False,
            "environment_changed": False,
            "wrapper_provenance": "NOT_VERIFIED",
            "git_execution": "NOT_EXECUTED",
            "release_readiness": "NOT_VERIFIED",
        }, sort_keys=True))
        return 1 if names else 0
    try:
        sha = (create(args.repo, args.version, args.message, args.prefix,
                      expected_head=args.expected_head,
                      isolate_indexed_config=args.isolate_indexed_config_for_local_only,
                      allow_scoped_safe_directory=args.allow_scoped_safe_directory,
                      git_executable_path=args.git_executable)
               if args.command == "create" else
               verify(args.repo, args.version, args.prefix,
                      expected_head=args.expected_head,
                      isolate_indexed_config=args.isolate_indexed_config_for_local_only,
                      allow_scoped_safe_directory=args.allow_scoped_safe_directory,
                      git_executable_path=args.git_executable))
    except (OSError, TagError) as exc:
        print(f"BLOCKED / RELEASE_NOT_TAGGED: {exc}", file=sys.stderr)
        return 1
    print(f"PASS: аннотированный тег {name_for(args.version, args.prefix)} подтверждён; SHA объекта: {sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
