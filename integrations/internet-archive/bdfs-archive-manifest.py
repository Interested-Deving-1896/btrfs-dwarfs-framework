#!/usr/bin/env python3
"""Create a local provenance manifest for an already-exported BDFS artifact.

This utility is intentionally local-only: it reads one regular artifact file,
computes its size and SHA-256 digest, and writes a JSON manifest. It does not
create snapshots, export images, contact Archive.org, or modify the artifact.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CHUNK_SIZE = 1024 * 1024
SCHEMA_VERSION = "1.0"


def describe_artifact(path: Path) -> dict[str, Any]:
    """Return a stable local identity and SHA-256 digest for a regular file."""
    try:
        info = path.lstat()
    except OSError as exc:
        raise ValueError(f"cannot access artifact: {exc}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError("artifact must not be a symbolic link")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("artifact must be a regular file")
    digest = hashlib.sha256()
    size = 0
    try:
        with path.open("rb") as stream:
            while chunk := stream.read(CHUNK_SIZE):
                digest.update(chunk)
                size += len(chunk)
    except OSError as exc:
        raise ValueError(f"cannot read artifact: {exc}") from exc
    return {
        "name": path.name,
        "size_bytes": size,
        "sha256": digest.hexdigest(),
    }


def build_manifest(
    artifact: Path,
    snapshot_id: str,
    source_revision: str | None = None,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Build a provenance manifest without changing or publishing the artifact."""
    if not snapshot_id.strip():
        raise ValueError("snapshot_id must not be empty")
    timestamp = created_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    return {
        "schema": "https://bdfs.dev/schemas/archive-provenance-1.0.json",
        "schema_version": SCHEMA_VERSION,
        "created_at": timestamp,
        "source": {
            "project": "BDFS",
            "snapshot_id": snapshot_id,
            "revision": source_revision,
        },
        "artifact": describe_artifact(artifact),
        "verification": {
            "algorithm": "sha256",
            "digest_scope": "exact local artifact bytes",
            "local_digest_computed": True,
            "remote_upload_performed": False,
            "remote_retrieval_verified": False,
        },
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create a local SHA-256 provenance manifest for an existing BDFS artifact."
    )
    parser.add_argument("artifact", type=Path, help="existing regular DwarFS or other artifact file")
    parser.add_argument("--snapshot-id", required=True, help="BDFS snapshot identifier")
    parser.add_argument("--source-revision", help="optional source Git commit or revision")
    parser.add_argument("--output", type=Path, help="manifest path (default: ARTIFACT.provenance.json)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    output = args.output or Path(f"{args.artifact}.provenance.json")
    try:
        manifest = build_manifest(args.artifact, args.snapshot_id, args.source_revision)
        encoded = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        output.write_text(encoded, encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
