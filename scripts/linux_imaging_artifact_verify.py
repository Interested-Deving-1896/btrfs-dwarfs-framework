#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only verification of a Linux Imaging Engine artifact record.

This command never modifies the artifact or its record. It opens only the
explicit path in the record, rejects symlink/non-regular targets, streams
SHA-256, and checks that the file identity and metadata stayed stable.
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

from jsonschema import Draft202012Validator, FormatChecker


class ArtifactVerificationError(ValueError):
    """Raised when an artifact record or its referenced file is unsafe/invalid."""


def _read_object(path: str | Path) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ArtifactVerificationError(f"cannot read JSON object {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ArtifactVerificationError(f"JSON input {path} must contain an object")
    return value


def _identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def verify_artifact_record(
    record: dict[str, Any], schema: dict[str, Any]
) -> dict[str, Any]:
    """Validate the record and compare its size/digest with the unchanged file."""
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(record),
        key=lambda error: list(error.absolute_path),
    )
    if errors:
        details = "; ".join(
            f"{'/'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
            for error in errors
        )
        raise ArtifactVerificationError(f"invalid artifact record: {details}")

    raw_path = record["path"]
    path = Path(raw_path)
    try:
        resolved = path.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ArtifactVerificationError(f"artifact path cannot be resolved: {exc}") from exc
    if str(resolved) != raw_path:
        raise ArtifactVerificationError("artifact path must be canonical and must not traverse symlinks")
    if path.is_symlink():
        raise ArtifactVerificationError("symbolic-link artifacts are not accepted")
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    # A caller-supplied FIFO must fail closed rather than block indefinitely.
    if hasattr(os, "O_NONBLOCK"):
        flags |= os.O_NONBLOCK
    try:
        descriptor = os.open(raw_path, flags)
    except OSError as exc:
        raise ArtifactVerificationError(f"cannot open artifact read-only: {exc}") from exc

    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ArtifactVerificationError("artifact must be a regular file")
        digest = hashlib.sha256()
        bytes_read = 0
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            while True:
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    break
                digest.update(chunk)
                bytes_read += len(chunk)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)

    if _identity(before) != _identity(after) or bytes_read != after.st_size:
        raise ArtifactVerificationError("artifact changed while it was being verified")
    actual_sha256 = digest.hexdigest()
    if after.st_size != record["size_bytes"]:
        raise ArtifactVerificationError(
            f"artifact size mismatch: record={record['size_bytes']} actual={after.st_size}"
        )
    if actual_sha256 != record["sha256"]:
        raise ArtifactVerificationError(
            f"artifact SHA-256 mismatch: record={record['sha256']} actual={actual_sha256}"
        )
    return {
        "result": "verified",
        "artifact_id": record["artifact_id"],
        "path": raw_path,
        "size_bytes": after.st_size,
        "sha256": actual_sha256,
        "read_only": True,
        "writes_performed": False,
    }


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", required=True, help="artifact record JSON")
    parser.add_argument(
        "--schema",
        default=str(root / "schemas/bdfs/linux-imaging-artifact.schema.json"),
        help="artifact record JSON Schema",
    )
    args = parser.parse_args(argv)
    try:
        result = verify_artifact_record(
            _read_object(args.record), _read_object(args.schema)
        )
    except ArtifactVerificationError as exc:
        print(json.dumps({"result": "rejected", "reason": str(exc)}, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
