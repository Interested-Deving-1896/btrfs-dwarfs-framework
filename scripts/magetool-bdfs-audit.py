#!/usr/bin/env python3
"""Bounded, offline, read-only MageTool workspace audit adapter for BDFS.

This is a narrow advisory scanner, not a security certification tool.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path
from typing import Any

DEFAULT_EXCLUDES = {".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__"}
RULES = (
    ("private-key-marker", re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "high"),
    ("credential-assignment", re.compile(
        rb"(?i)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\b"
        rb"\s*[:=]\s*['\"]?([A-Za-z0-9_./+=:-]{12,})"
    ), "medium"),
    ("cloud-access-key", re.compile(rb"\bAKIA[0-9A-Z]{16}\b"), "high"),
)
CHUNK = 1024 * 1024


class AuditLimitError(ValueError):
    """Raised when a workspace exceeds a configured safety budget."""


def _inside(root: Path, candidate: Path) -> bool:
    try:
        candidate.relative_to(root)
        return True
    except ValueError:
        return False


def _read_regular_file(path: Path, max_bytes: int) -> bytes:
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("candidate is not a regular file")
        if info.st_size > max_bytes:
            raise AuditLimitError("file exceeds per-file byte limit")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, min(CHUNK, max_bytes + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise AuditLimitError("file exceeds per-file byte limit")
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


def audit_workspace(
    workspace: str | Path,
    *,
    max_files: int = 5000,
    max_file_bytes: int = 1024 * 1024,
    max_total_bytes: int = 32 * 1024 * 1024,
    max_depth: int = 32,
    excludes: set[str] | None = None,
) -> dict[str, Any]:
    root_arg = Path(workspace).expanduser()
    root = root_arg.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("workspace must resolve to an existing directory")
    if min(max_files, max_file_bytes, max_total_bytes, max_depth) < 1:
        raise ValueError("all limits must be positive")
    excluded = DEFAULT_EXCLUDES | (excludes or set())
    entries: list[dict[str, Any]] = []
    findings: list[dict[str, str]] = []
    total_bytes = 0
    file_count = 0
    stack: list[tuple[Path, int]] = [(root, 0)]

    while stack:
        directory, depth = stack.pop()
        try:
            children = sorted(os.scandir(directory), key=lambda item: item.name, reverse=True)
        except OSError as exc:
            raise ValueError("workspace traversal failed") from exc
        for child in children:
            if child.name in excluded:
                continue
            path = Path(child.path)
            rel = path.relative_to(root).as_posix()
            try:
                if child.is_symlink():
                    try:
                        resolved_target = path.resolve(strict=False)
                        escapes_root = not _inside(root, resolved_target)
                    except OSError:
                        escapes_root = True
                    entries.append({
                        "path": rel,
                        "type": "symlink",
                        "escape": escapes_root,
                    })
                    continue
                resolved = path.resolve(strict=True)
                if not _inside(root, resolved):
                    raise ValueError("workspace entry escapes approved root")
                if child.is_dir(follow_symlinks=False):
                    if depth >= max_depth:
                        raise AuditLimitError("workspace exceeds maximum directory depth")
                    entries.append({"path": rel, "type": "directory"})
                    stack.append((path, depth + 1))
                    continue
                if not child.is_file(follow_symlinks=False):
                    entries.append({"path": rel, "type": "special"})
                    continue
                file_count += 1
                if file_count > max_files:
                    raise AuditLimitError("workspace exceeds maximum file count")
                remaining = max_total_bytes - total_bytes
                data = _read_regular_file(path, min(max_file_bytes, remaining))
                total_bytes += len(data)
                if total_bytes > max_total_bytes:
                    raise AuditLimitError("workspace exceeds total byte limit")
                entries.append({
                    "path": rel,
                    "type": "file",
                    "size": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                })
                for rule_id, pattern, severity in RULES:
                    if pattern.search(data):
                        findings.append({"path": rel, "rule": rule_id, "severity": severity})
            except FileNotFoundError:
                raise ValueError("workspace changed during audit") from None
            except OSError as exc:
                raise ValueError("workspace file could not be safely read") from exc

    entries.sort(key=lambda item: (item["path"], item["type"]))
    findings.sort(key=lambda item: (item["path"], item["rule"], item["severity"]))
    return {
        "schema_version": "1.0.0",
        "tool": "bdfs-magetool-offline-adapter",
        "mode": "offline_read_only_advisory",
        "workspace": {"root_kind": "explicit_directory", "file_count": file_count, "bytes_read": total_bytes},
        "entries": entries,
        "findings": findings,
        "limitations": [
            "pattern matching is incomplete and may produce false positives or false negatives",
            "no finding or clean result is a security or merge authorization",
            "symlinks are recorded but never followed",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, help="explicit approved workspace directory")
    parser.add_argument("--max-files", type=int, default=5000)
    parser.add_argument("--max-file-bytes", type=int, default=1024 * 1024)
    parser.add_argument("--max-total-bytes", type=int, default=32 * 1024 * 1024)
    parser.add_argument("--max-depth", type=int, default=32)
    parser.add_argument("--exclude", action="append", default=[], help="additional directory name to exclude")
    args = parser.parse_args()
    try:
        result = audit_workspace(
            args.workspace,
            max_files=args.max_files,
            max_file_bytes=args.max_file_bytes,
            max_total_bytes=args.max_total_bytes,
            max_depth=args.max_depth,
            excludes=set(args.exclude),
        )
    except (OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc), "status": "rejected"}, sort_keys=True), file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, sort_keys=True, separators=(",", ":"))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
