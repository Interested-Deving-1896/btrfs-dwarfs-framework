#!/usr/bin/env python3
"""Verify and optionally quarantine-stage a local AHE v1 artifact (never activate it)."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

class StageError(ValueError):
    pass

def verify(envelope_path: Path, artifact_path: Path, require_approval: bool = True) -> dict:
    try:
        envelope = json.loads(envelope_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StageError(f"cannot read envelope: {exc}") from exc
    if not isinstance(envelope, dict) or envelope.get("schema_id") != "org.openos.agnostic-handoff" or envelope.get("schema_version") != "1.0.0":
        raise StageError("unsupported or malformed AHE envelope")
    try:
        uuid.UUID(envelope.get("handoff_id", ""))
    except (ValueError, TypeError, AttributeError) as exc:
        raise StageError("handoff_id must be a UUID") from exc
    artifact = envelope.get("artifact")
    if not isinstance(artifact, dict):
        raise StageError("artifact metadata is required")
    if require_approval:
        auth = envelope.get("authorization", {})
        if not isinstance(auth, dict) or auth.get("decision") != "approved" or not auth.get("approval_ref") or not auth.get("policy_ref"):
            raise StageError("approved authorization evidence is required for staging")
    if artifact_path.is_symlink() or not artifact_path.is_file():
        raise StageError("source artifact must be a regular, non-symlink file")
    digest = hashlib.sha256()
    size = 0
    with artifact_path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            size += len(chunk); digest.update(chunk)
    if type(artifact.get("size_bytes")) is not int or size != artifact["size_bytes"]:
        raise StageError("artifact size mismatch")
    expected = artifact.get("sha256")
    if not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected) or digest.hexdigest() != expected:
        raise StageError("artifact SHA-256 mismatch")
    name = artifact.get("name")
    if not isinstance(name, str) or not name or name in {".", ".."} or Path(name).name != name or "/" in name or "\\" in name:
        raise StageError("artifact name must be a plain filename")
    return {"envelope": envelope, "name": name, "size_bytes": size, "sha256": digest.hexdigest()}

def stage_verified(record: dict, source: Path, quarantine: Path) -> Path:
    if quarantine.is_symlink() or not quarantine.is_dir():
        raise StageError("quarantine directory must already exist and must not be a symlink")
    root = quarantine.resolve(strict=True)
    destination = root / f'{record["envelope"]["handoff_id"]}-{record["name"]}'
    if destination.exists() or destination.is_symlink():
        raise StageError("destination already exists; refusing overwrite/replay")
    fd, temp_name = tempfile.mkstemp(prefix=".ahe-", dir=str(root))
    os.close(fd)
    temp = Path(temp_name)
    try:
        with source.open("rb") as src, temp.open("wb") as dst:
            shutil.copyfileobj(src, dst, length=1024 * 1024)
            dst.flush(); os.fsync(dst.fileno())
        # Re-check bytes copied; source may have changed after initial validation.
        digest = hashlib.sha256(temp.read_bytes()).hexdigest()
        if digest != record["sha256"] or temp.stat().st_size != record["size_bytes"]:
            raise StageError("source changed during staging; temporary artifact rejected")
        os.link(temp, destination, follow_symlinks=False)
        return destination
    except FileExistsError as exc:
        raise StageError("destination already exists; refusing overwrite/replay") from exc
    finally:
        try: temp.unlink()
        except FileNotFoundError: pass

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--envelope", required=True, type=Path)
    parser.add_argument("--artifact", required=True, type=Path)
    parser.add_argument("--quarantine", type=Path, help="existing isolated quarantine directory")
    parser.add_argument("--stage", action="store_true", help="write a verified copy; without this flag, only validate")
    args = parser.parse_args(argv)
    try:
        record = verify(args.envelope, args.artifact)
        staged = None
        if args.stage:
            if args.quarantine is None:
                raise StageError("--quarantine is required with --stage")
            staged = str(stage_verified(record, args.artifact, args.quarantine))
        print(json.dumps({"valid": True, "staged": staged is not None, "destination": staged,
                          "handoff_id": record["envelope"]["handoff_id"], "size_bytes": record["size_bytes"],
                          "sha256": record["sha256"], "activation": "not_performed"}, sort_keys=True))
        return 0
    except (OSError, StageError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, sort_keys=True), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
