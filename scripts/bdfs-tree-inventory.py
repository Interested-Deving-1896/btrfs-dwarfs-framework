#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only, deterministic directory-tree inventory for BDFS.

Symlinks are recorded as links and never followed. Traversal does not cross
filesystem/device boundaries. No writes are made beneath the inventory root.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any


def safe_relative(parts: tuple[str, ...]) -> str:
    if not parts or any(part in ("", ".", "..") or "/" in part or "\\" in part for part in parts):
        raise ValueError(f"unsafe relative path components: {parts!r}")
    return "/".join(parts)


def sha256_file(path: Path, expected: os.stat_result) -> str:
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags)
    digest = hashlib.sha256()
    try:
        actual = os.fstat(fd)
        if not stat.S_ISREG(actual.st_mode):
            raise RuntimeError(f"file changed type during inventory: {path}")
        if (actual.st_dev, actual.st_ino) != (expected.st_dev, expected.st_ino):
            raise RuntimeError(f"file changed during inventory: {path}")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    finally:
        os.close(fd)
    return digest.hexdigest()


def inventory(root: Path, root_kind: str, manifest_id: str, profile_id: str | None = None,
              excludes: tuple[str, ...] = ()) -> dict[str, Any]:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"inventory root is not a directory: {root}")
    root_stat = root.stat()
    root_device = root_stat.st_dev
    entries: list[dict[str, Any]] = []

    def visit(directory: Path, components: tuple[str, ...]) -> None:
        with os.scandir(directory) as iterator:
            children = sorted(iterator, key=lambda item: item.name)
        for child in children:
            rel_parts = components + (child.name,)
            rel = safe_relative(rel_parts)
            if any(rel == item or rel.startswith(item.rstrip("/") + "/") for item in excludes):
                continue
            path = directory / child.name
            info = child.stat(follow_symlinks=False)
            mode = format(stat.S_IMODE(info.st_mode), "04o")
            base: dict[str, Any] = {
                "path": rel,
                "mode": mode,
                "device_id": int(info.st_dev),
            }
            if stat.S_ISLNK(info.st_mode):
                base.update(type="symlink", symlink_target=os.readlink(path))
            elif stat.S_ISDIR(info.st_mode):
                base.update(type="directory")
                entries.append(base)
                if info.st_dev == root_device:
                    visit(path, rel_parts)
                continue
            elif stat.S_ISREG(info.st_mode):
                digest = sha256_file(path, info)
                size = int(info.st_size)
                base.update(
                    type="file",
                    size=size,
                    sha256=digest,
                    content_digest={
                        "schema_version": "1.0",
                        "algorithm": "sha-256",
                        "encoding": "hex-lower",
                        "scope": "file",
                        "canonicalization": "raw-bytes-v1",
                        "subject": rel,
                        "value": digest,
                        "size_bytes": size,
                    },
                )
            else:
                base.update(type="special")
            entries.append(base)

    visit(root, ())
    entries.sort(key=lambda item: item["path"])
    result: dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_id": manifest_id,
        "root_kind": root_kind,
        "entries": entries,
    }
    if profile_id:
        result["profile_id"] = profile_id
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="explicit directory to inventory")
    parser.add_argument("--root-kind", required=True, choices=[
        "repository-source", "kernel-source", "kernel-build", "distro-source",
        "package-staging", "target-rootfs", "btrfs-metadata",
    ])
    parser.add_argument("--manifest-id", required=True)
    parser.add_argument("--profile-id")
    parser.add_argument("--exclude", action="append", default=[], help="relative path to omit (repeatable)")
    parser.add_argument("--output", type=Path, help="write JSON here; stdout when omitted")
    args = parser.parse_args(argv)
    if not args.manifest_id or len(args.manifest_id) > 96:
        parser.error("--manifest-id must be a non-empty identifier of at most 96 characters")
    try:
        result = inventory(args.root, args.root_kind, args.manifest_id, args.profile_id, tuple(args.exclude))
        payload = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(payload, encoding="utf-8")
        else:
            sys.stdout.write(payload)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"bdfs-tree-inventory: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
