#!/usr/bin/env python3
"""Read-only inventory of every committed blob in a trusted release checkout."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

MAX_FILE = 1024 * 1024
MAX_FILES = 5000
MAX_TREE = 2 * 1024 * 1024
LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"\n]*\")?\)")


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), "--no-pager", *args],
        stdin=subprocess.DEVNULL, capture_output=True, check=True,
        timeout=30,
    ).stdout


def tree_rows(raw):
    if len(raw) > MAX_TREE or not raw.endswith(b"\0"):
        raise ValueError("TREE_LIMIT_OR_FRAMING")
    rows = []
    for item in raw[:-1].split(b"\0"):
        header, name = item.split(b"\t", 1)
        mode, kind, oid, size = header.decode("ascii").split()
        path = name.decode("utf-8", errors="strict")
        parts = path.split("/")
        if (mode not in ("100644", "100755") or kind != "blob"
                or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid)
                or any(p in ("", ".", "..") for p in parts)
                or "\\" in path or any(ord(ch) < 32 for ch in path)
                or not size.isascii() or not size.isdecimal()):
            raise ValueError("TREE_ENTRY_UNSUPPORTED")
        rows.append((path, oid, int(size)))
    if not rows or len(rows) > MAX_FILES or len({p for p, _, _ in rows}) != len(rows):
        raise ValueError("TREE_COUNT_OR_DUPLICATE")
    return rows


def relative_links(path, text, paths):
    # Deliberately limited Markdown inline-link syntax; anchors and external
    # URLs are not claimed checked. Fences and inline code are examples.
    text = re.sub(r"(?ms)^ {0,3}(\x60{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "", text)
    text = re.sub(r"\x60[^\x60\n]*\x60", "", text)
    missing = set()
    for match in LINK.finditer(text):
        target = urlsplit(match.group(1))
        if target.scheme or target.netloc or not target.path or target.path.startswith("/"):
            continue
        rel = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(target.path)))
        if rel not in paths:
            missing.add(rel)
    return sorted(missing)


def inspect(repo, emit):
    commit = git(repo, "rev-parse", "HEAD").decode("ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        raise ValueError("HEAD_INVALID")
    rows = tree_rows(git(repo, "ls-tree", "-r", "-z", "-l", "--full-tree", commit))
    paths = {path for path, _, _ in rows}
    dirs = {str(parent) for path in paths for parent in PurePosixPath(path).parents}
    totals = {"files": 0, "bytes": 0, "python": 0, "json": 0, "markdown": 0, "other_text": 0,
              "syntax_errors": 0, "link_review_files": 0, "link_review_count": 0}
    for path, oid, size in rows:
        if not 0 < size <= MAX_FILE:
            raise ValueError("BLOB_SIZE_INVALID")
        data = git(repo, "cat-file", "blob", oid)
        header = f"blob {len(data)}\0".encode("ascii")
        h = hashlib.new("sha1" if len(oid) == 40 else "sha256", usedforsecurity=False)
        h.update(header)
        h.update(data)
        if len(data) != size or h.hexdigest() != oid or b"\0" in data:
            raise ValueError("BLOB_IDENTITY_OR_TEXT_INVALID")
        body = data.decode("utf-8", errors="strict")
        if not body.strip():
            raise ValueError("EMPTY_TEXT")
        suffix = PurePosixPath(path).suffix.lower()
        category = {".py": "python", ".json": "json", ".md": "markdown"}.get(suffix, "other_text")
        status = "PASS"
        missing = []
        try:
            if category == "python":
                ast.parse(body, filename=path)
            elif category == "json":
                json.loads(body)
            elif category == "markdown":
                missing = relative_links(path, body, paths | dirs)
        except (SyntaxError, ValueError):
            status = "FAIL"
            totals["syntax_errors"] += 1
        if missing:
            totals["link_review_files"] += 1
            totals["link_review_count"] += len(missing)
            status = "REVIEW" if status == "PASS" else status
        totals["files"] += 1
        totals["bytes"] += size
        totals[category] += 1
        emit("AUDIT_FILE", {"path": path, "oid": oid, "bytes": size, "category": category,
                            "status": status, "missing_relative_links": missing})
    if git(repo, "rev-parse", "HEAD").decode("ascii").strip() != commit:
        raise ValueError("HEAD_CHANGED")
    result = {"commit": commit, **totals, "blob_identity": "PASS",
              "semantic_review": "NOT_PERFORMED",
              "external_links": "NOT_PERFORMED", "anchors": "NOT_PERFORMED",
              "markdown_link_scope": "BASIC_INLINE_RELATIVE",
              "yaml_semantic_validation": "NOT_PERFORMED"}
    emit("AUDIT_SUMMARY", result)
    return 1 if totals["syntax_errors"] else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    args = parser.parse_args()
    def emit(label, obj):
        print(label + ": " + json.dumps(obj, ensure_ascii=True, sort_keys=True))
    try:
        return inspect(args.repo.resolve(strict=True), emit)
    except (OSError, UnicodeError, ValueError, subprocess.SubprocessError):
        print("BLOCKED: RELEASE_INVENTORY_INVALID", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
