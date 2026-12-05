#!/usr/bin/env python3
"""Commit a verified BDFS artifact into an explicit local content-addressed store.

This is a filesystem CAS backend, not a Btrfs/DwarFS volume manager. It never
imports into Incus, launches guests, scans payload contents, or publishes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Missing dependency: install jsonschema (python3 -m pip install jsonschema)") from exc

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "doc" / "schemas" / "bdfs-artifact-manifest.schema.json"
SHA256 = re.compile(r"^sha256:([0-9a-f]{64})$")
ARTIFACT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
CHUNK_SIZE = 1024 * 1024


class StoreError(ValueError):
    """Unsafe or invalid local artifact store operation."""


def load_json(path: Path) -> Any:
    if path.is_symlink() or not path.is_file():
        raise StoreError(f"{path}: must be a regular, non-symlink file")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StoreError(f"{path}: {exc}") from exc


def ensure_directory(path: Path) -> None:
    if path.is_symlink():
        raise StoreError(f"refusing symlink directory: {path}")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink() or not path.is_dir():
        raise StoreError(f"not a safe directory: {path}")


def hash_regular_file(path: Path) -> tuple[str, int]:
    if path.is_symlink():
        raise StoreError("payload must not be a symlink")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise StoreError(f"cannot open payload safely: {exc}") from exc
    digest = hashlib.sha256()
    size = 0
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise StoreError("payload must be a regular file")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
                digest.update(chunk)
                size += len(chunk)
    finally:
        os.close(fd)
    return digest.hexdigest(), size


def validate_manifest(manifest: Any, schema: Any) -> None:
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(manifest),
        key=lambda error: list(error.absolute_path),
    )
    if errors:
        raise StoreError("; ".join(
            f"{'.'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
            for error in errors
        ))


def commit_artifact(manifest: Any, payload: Path, store: Path, schema: Any) -> dict[str, Any]:
    validate_manifest(manifest, schema)
    if not isinstance(manifest, dict):
        raise StoreError("manifest must be an object")
    artifact_id = manifest.get("artifactId")
    if not isinstance(artifact_id, str) or not ARTIFACT_ID.fullmatch(artifact_id):
        raise StoreError("artifactId is invalid")
    payload_meta = manifest.get("payload")
    if not isinstance(payload_meta, dict):
        raise StoreError("manifest.payload is required")
    match = SHA256.fullmatch(str(payload_meta.get("digest", "")))
    if not match:
        raise StoreError("only sha256 payload digests are supported by this store")
    expected_digest = match.group(1)
    expected_size = payload_meta.get("sizeBytes")
    if not isinstance(expected_size, int) or expected_size < 0:
        raise StoreError("payload.sizeBytes must be a non-negative integer")

    actual_digest, actual_size = hash_regular_file(payload)
    if actual_digest != expected_digest or actual_size != expected_size:
        raise StoreError("payload bytes do not match manifest digest and size")

    if store.is_symlink():
        raise StoreError("store root must not be a symlink")
    ensure_directory(store)
    objects = store / "objects" / "sha256" / expected_digest[:2]
    manifests = store / "manifests"
    ensure_directory(store / "objects")
    ensure_directory(store / "objects" / "sha256")
    ensure_directory(objects)
    ensure_directory(manifests)
    object_path = objects / expected_digest
    relative_object = f"objects/sha256/{expected_digest[:2]}/{expected_digest}"
    manifest_path = manifests / f"{artifact_id}.json"

    committed = False
    if object_path.exists() or object_path.is_symlink():
        if object_path.is_symlink() or not object_path.is_file():
            raise StoreError("existing content-addressed object is not a regular file")
        digest, size = hash_regular_file(object_path)
        if digest != expected_digest or size != expected_size:
            raise StoreError("existing content-addressed object failed integrity verification")
    else:
        fd, temp_name = tempfile.mkstemp(prefix=".incoming-", dir=objects)
        temp_path = Path(temp_name)
        try:
            digest = hashlib.sha256()
            size = 0
            with os.fdopen(fd, "wb") as target, payload.open("rb") as source:
                for chunk in iter(lambda: source.read(CHUNK_SIZE), b""):
                    target.write(chunk)
                    digest.update(chunk)
                    size += len(chunk)
                target.flush()
                os.fsync(target.fileno())
            if digest.hexdigest() != expected_digest or size != expected_size:
                raise StoreError("payload changed while being staged")
            os.chmod(temp_path, 0o444)
            try:
                os.link(temp_path, object_path, follow_symlinks=False)
                committed = True
            except FileExistsError:
                digest, size = hash_regular_file(object_path)
                if digest != expected_digest or size != expected_size:
                    raise StoreError("racing writer created an invalid content-addressed object")
        finally:
            temp_path.unlink(missing_ok=True)

    committed_manifest = json.loads(json.dumps(manifest))
    committed_manifest["payload"]["uri"] = relative_object
    annotations = committed_manifest.setdefault("annotations", {})
    if not isinstance(annotations, dict):
        raise StoreError("manifest.annotations must be an object")
    annotations["storageBackend"] = "bdfs-local-cas"
    annotations["storageCommit"] = "committed"
    validate_manifest(committed_manifest, schema)
    serialized = (json.dumps(committed_manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")

    if manifest_path.exists() or manifest_path.is_symlink():
        if manifest_path.is_symlink() or not manifest_path.is_file():
            raise StoreError("existing manifest path is not a regular file")
        if manifest_path.read_bytes() == serialized:
            return {
                "result": "already-committed",
                "artifact_id": artifact_id,
                "object": relative_object,
                "manifest": str(manifest_path),
                "payload_sha256": expected_digest,
                "side_effects": False,
            }
        raise StoreError("artifactId already exists with different manifest content")

    fd = os.open(manifest_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                 getattr(os, "O_NOFOLLOW", 0), 0o444)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(serialized)
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        manifest_path.unlink(missing_ok=True)
        raise
    return {
        "result": "committed",
        "artifact_id": artifact_id,
        "object": relative_object,
        "manifest": str(manifest_path),
        "payload_sha256": expected_digest,
        "side_effects": True,
        "incus_imported": False,
        "guest_launched": False,
        "published": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--payload", required=True, type=Path)
    parser.add_argument("--store", required=True, type=Path,
                        help="explicit local BDFS CAS root; no default path is used")
    parser.add_argument("--schema", type=Path, default=SCHEMA_PATH)
    args = parser.parse_args()
    try:
        manifest = load_json(args.manifest)
        schema = load_json(args.schema)
        result = commit_artifact(manifest, args.payload, args.store, schema)
    except (StoreError, OSError, ValueError) as exc:
        print(json.dumps({"result": "rejected", "error": str(exc), "side_effects": False},
                         sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
