#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Copy-preserving, hash-checked Linux Imaging artifact staging.

Dry-run is the default. A copy requires the explicit --confirm-copy switch.
This tool never invokes an imaging backend, changes the source, or creates
BDFS workspaces/snapshots.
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


class StagingError(ValueError):
    """Raised when a staging request or filesystem object is unsafe."""


_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _validate_path(raw: str, label: str) -> tuple[str, ...]:
    if not isinstance(raw, str) or not os.path.isabs(raw) or os.path.normpath(raw) != raw:
        raise StagingError(f"{label} must be an absolute normalized path")
    parts = Path(raw).parts
    if len(parts) < 2 or any(part in ("", ".", "..") for part in parts[1:]):
        raise StagingError(f"{label} must name a file below the filesystem root")
    return parts


def _open_parent(parts: tuple[str, ...]) -> int:
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        raise StagingError("platform lacks required no-follow directory-open support")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    current = os.open("/", flags)
    try:
        for component in parts[1:-1]:
            nxt = os.open(component, flags, dir_fd=current)
            os.close(current)
            current = nxt
        return current
    except OSError:
        os.close(current)
        raise


def _open_source(parts: tuple[str, ...]) -> tuple[int, int]:
    try:
        parent = _open_parent(parts)
        flags = os.O_RDONLY | os.O_NOFOLLOW
        if hasattr(os, "O_CLOEXEC"):
            flags |= os.O_CLOEXEC
        if hasattr(os, "O_NONBLOCK"):
            flags |= os.O_NONBLOCK
        try:
            fd = os.open(parts[-1], flags, dir_fd=parent)
        finally:
            os.close(parent)
    except OSError as exc:
        raise StagingError(f"cannot safely open source: {exc}") from exc
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        os.close(fd)
        raise StagingError("source must be a regular file")
    return fd, info


def _hash_fd(fd: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    count = 0
    os.lseek(fd, 0, os.SEEK_SET)
    while True:
        chunk = os.read(fd, 1024 * 1024)
        if not chunk:
            break
        digest.update(chunk)
        count += len(chunk)
    return digest.hexdigest(), count


def stage_artifact(
    source: str,
    destination: str,
    expected_sha256: str,
    expected_size: int,
    *,
    apply: bool = False,
) -> dict[str, Any]:
    """Validate source and destination; copy only when apply=True.

    Destination creation is exclusive and no-follow. Existing files are never
    overwritten. The source is opened read-only and is never renamed/deleted.
    """
    source_parts = _validate_path(source, "source")
    destination_parts = _validate_path(destination, "destination")
    if source == destination:
        raise StagingError("source and destination must be different paths")
    if not isinstance(expected_sha256, str) or not _SHA256.fullmatch(expected_sha256):
        raise StagingError("expected_sha256 must be 64 lowercase hexadecimal characters")
    if isinstance(expected_size, bool) or not isinstance(expected_size, int) or expected_size < 0:
        raise StagingError("expected_size must be a non-negative integer")

    source_fd, before = _open_source(source_parts)
    try:
        actual_digest, actual_size = _hash_fd(source_fd)
        if (before.st_size, actual_size, actual_digest) != (
            expected_size, expected_size, expected_sha256
        ):
            raise StagingError("source size or SHA-256 does not match the supplied record")
        after_read = os.fstat(source_fd)
        identity = lambda x: (x.st_dev, x.st_ino, x.st_size, x.st_mtime_ns, x.st_ctime_ns)
        if identity(before) != identity(after_read):
            raise StagingError("source changed during pre-copy verification")

        result = {
            "result": "ready" if not apply else "staged",
            "source": source,
            "destination": destination,
            "size_bytes": actual_size,
            "sha256": actual_digest,
            "source_preserved": True,
            "writes_performed": False,
            "execution_mode": "dry-run" if not apply else "copy",
        }
        if not apply:
            return result

        try:
            destination_parent = _open_parent(destination_parts)
        except OSError as exc:
            raise StagingError(f"cannot safely open destination parent: {exc}") from exc
        created = False
        destination_fd = -1
        try:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
            if hasattr(os, "O_CLOEXEC"):
                flags |= os.O_CLOEXEC
            try:
                destination_fd = os.open(
                    destination_parts[-1], flags, 0o600, dir_fd=destination_parent
                )
                created = True
            except FileExistsError as exc:
                raise StagingError("destination already exists; refusing to overwrite") from exc
            except OSError as exc:
                raise StagingError(f"cannot create destination exclusively: {exc}") from exc

            os.lseek(source_fd, 0, os.SEEK_SET)
            copied = hashlib.sha256()
            copied_size = 0
            while True:
                chunk = os.read(source_fd, 1024 * 1024)
                if not chunk:
                    break
                view = memoryview(chunk)
                while view:
                    written = os.write(destination_fd, view)
                    if written <= 0:
                        raise StagingError("short write while staging artifact")
                    view = view[written:]
                copied.update(chunk)
                copied_size += len(chunk)
            os.fsync(destination_fd)
            source_after = os.fstat(source_fd)
            if identity(before) != identity(source_after):
                raise StagingError("source changed during copy")
            if copied_size != expected_size or copied.hexdigest() != expected_sha256:
                raise StagingError("copied bytes do not match expected size and SHA-256")
            os.close(destination_fd)
            destination_fd = -1

            # Re-open the new destination relative to the pinned parent and
            # independently hash it before reporting success.
            check_flags = os.O_RDONLY | os.O_NOFOLLOW
            if hasattr(os, "O_CLOEXEC"):
                check_flags |= os.O_CLOEXEC
            check_fd = os.open(destination_parts[-1], check_flags, dir_fd=destination_parent)
            try:
                check_info = os.fstat(check_fd)
                if not stat.S_ISREG(check_info.st_mode):
                    raise StagingError("staged destination is not a regular file")
                check_digest, check_size = _hash_fd(check_fd)
                if check_size != expected_size or check_digest != expected_sha256:
                    raise StagingError("destination verification failed")
            finally:
                os.close(check_fd)
            result.update({
                "result": "staged",
                "writes_performed": True,
                "destination_verified": True,
            })
            return result
        except Exception:
            if destination_fd >= 0:
                os.close(destination_fd)
            if created:
                try:
                    os.unlink(destination_parts[-1], dir_fd=destination_parent)
                except OSError:
                    pass
            raise
        finally:
            os.close(destination_parent)
    finally:
        os.close(source_fd)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="existing source artifact (absolute path)")
    parser.add_argument("--destination", required=True, help="new destination path (absolute path)")
    parser.add_argument("--sha256", required=True, help="expected lowercase SHA-256")
    parser.add_argument("--size-bytes", required=True, type=int, help="expected source size")
    parser.add_argument(
        "--confirm-copy", action="store_true",
        help="explicitly create the destination copy; without this flag the command is dry-run",
    )
    args = parser.parse_args(argv)
    try:
        result = stage_artifact(
            args.source, args.destination, args.sha256, args.size_bytes,
            apply=args.confirm_copy,
        )
    except (StagingError, OSError) as exc:
        print(json.dumps({"result": "rejected", "reason": str(exc)}, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
