#!/usr/bin/env python3
"""Create a BDFS VM-disk manifest from a verified QEMU adapter report.

This writes metadata only. It does not move payload bytes into BDFS storage,
perform security scanning, import into Incus, or authorize publication.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Missing dependency: install jsonschema (python3 -m pip install jsonschema)") from exc

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "doc" / "schemas" / "bdfs-artifact-manifest.schema.json"
FORMATS = {"raw", "qcow2", "vmdk"}
SHA256 = re.compile(r"^[0-9a-f]{64}$")


class ManifestError(ValueError):
    """Invalid report, payload, or manifest."""


def load_json(path: Path) -> Any:
    if path.is_symlink() or not path.is_file():
        raise ManifestError(f"{path}: must be a regular, non-symlink file")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"{path}: {exc}") from exc


def digest_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def build_manifest(report: Any, payload_path: Path) -> dict[str, Any]:
    if not isinstance(report, dict) or report.get("result") != "converted-and-verified":
        raise ManifestError("adapter report must have result=converted-and-verified")
    if report.get("incus_imported") is not False or report.get("guest_launched") is not False:
        raise ManifestError("report indicates an unexpected Incus import or guest launch")
    source, output = report.get("source"), report.get("output")
    if not isinstance(source, dict) or not isinstance(output, dict):
        raise ManifestError("report must contain source and output objects")
    fmt = output.get("format")
    if fmt not in FORMATS:
        raise ManifestError(f"unsupported VM disk payload format: {fmt!r}")
    expected = output.get("sha256")
    if not isinstance(expected, str) or not SHA256.fullmatch(expected):
        raise ManifestError("report output SHA-256 is missing or malformed")
    if not isinstance(output.get("size_bytes"), int) or output["size_bytes"] < 0:
        raise ManifestError("report output size_bytes is missing or invalid")
    if not isinstance(source.get("sha256"), str) or not SHA256.fullmatch(source["sha256"]):
        raise ManifestError("report source SHA-256 is missing or malformed")
    if payload_path.is_symlink() or not payload_path.is_file():
        raise ManifestError("payload must be a regular, non-symlink file")
    actual_digest, actual_size = digest_file(payload_path)
    if actual_digest != expected or actual_size != output["size_bytes"]:
        raise ManifestError("payload bytes do not match adapter report digest and size")
    qemu_info = output.get("qemu_info")
    if not isinstance(qemu_info, dict) or qemu_info.get("format") != fmt:
        raise ManifestError("adapter report lacks matching qemu-img output format evidence")
    adapter = report.get("adapter")
    if not isinstance(adapter, dict) or adapter.get("id") != "bdfs-qemu-img":
        raise ManifestError("report does not identify the expected BDFS QEMU adapter")
    version = adapter.get("version")
    if not isinstance(version, str) or not version.strip():
        raise ManifestError("adapter version evidence is required")

    warnings = report.get("warnings", [])
    if not isinstance(warnings, list) or not all(isinstance(item, str) for item in warnings):
        raise ManifestError("report warnings must be a list of strings")
    return {
        "schemaVersion": "1.0",
        "artifactId": f"bdfs-vm-disk-{expected}",
        "kind": "vm-image",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "source": {
            "adapter": "bdfs-qemu-img",
            "reference": f"sha256:{source['sha256']}",
            "revision": version,
        },
        "payload": {
            "format": fmt,
            "mediaType": {
                "raw": "application/octet-stream",
                "qcow2": "application/x-qemu-disk",
                "vmdk": "application/x-vmdk",
            }[fmt],
            "sizeBytes": actual_size,
            "digest": f"sha256:{actual_digest}",
        },
        "capabilities": ["inspect", "export"],
        "conversion": {
            "lossy": True,
            "warnings": sorted(set(warnings + [
                "Manifest generation does not establish VM bootability.",
                "Security scanning and machine-identity review are required before import or publication.",
            ])),
            "omittedMetadata": [
                "firmware-mode",
                "virtual-hardware-version",
                "disk-controller-and-bus",
                "boot-order",
                "auxiliary-disks",
                "security-review",
                "boot-qualification",
            ],
        },
        "annotations": {
            "parentSha256": source["sha256"],
            "qemuImgVersion": version,
            "bootability": "unqualified",
            "securityReview": "required",
            "storageCommit": "not-performed",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="JSON report from bdfs-qemu-disk-adapter.py convert")
    parser.add_argument("--payload", required=True, type=Path, help="verified output disk file")
    parser.add_argument("--output", required=True, type=Path, help="new manifest path; must not exist")
    parser.add_argument("--schema", type=Path, default=SCHEMA_PATH)
    args = parser.parse_args()
    try:
        report = load_json(args.report)
        schema = load_json(args.schema)
        manifest = build_manifest(report, args.payload)
        errors = sorted(
            Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(manifest),
            key=lambda error: list(error.absolute_path),
        )
        if errors:
            raise ManifestError("; ".join(
                f"{'.'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
                for error in errors
            ))
        if args.output.exists() or args.output.is_symlink():
            raise ManifestError("output manifest already exists; refusing to overwrite")
        parent = args.output.parent.resolve(strict=True)
        target = parent / args.output.name
        if target == args.payload.resolve(strict=True):
            raise ManifestError("manifest output must not replace the payload")
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        fd = os.open(target, flags, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(manifest, stream, indent=2, sort_keys=True)
                stream.write("\n")
        except Exception:
            target.unlink(missing_ok=True)
            raise
    except (ManifestError, OSError, ValueError) as exc:
        print(json.dumps({"result": "rejected", "error": str(exc), "side_effects": False},
                         sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps({
        "result": "manifest-created-for-review",
        "artifact_id": manifest["artifactId"],
        "manifest": str(target),
        "payload_sha256": manifest["payload"]["digest"],
        "bootability": "unqualified",
        "security_review": "required",
        "storage_committed": False,
        "imported": False,
        "published": False,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
