#!/usr/bin/env python3
"""Offline, read-only verifier for Incus Engine Subsystem artifacts entering BDFS/IncusOS."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tarfile
from pathlib import Path, PurePosixPath
from typing import Any

ALLOWED_COMPONENTS = {"linux-toolkit"}
ALLOWED_FORMATS = {"dwarfs", "tar", "tar.gz", "oci-archive", "incus-image"}
ALLOWED_KINDS = {"rootfs", "incus-image", "filesystem-image"}
ARCHIVE_FORMATS = {"tar", "tar.gz", "oci-archive", "incus-image"}
HEX40 = re.compile(r"^[0-9a-f]{40}$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
CANONICAL_REPOSITORY = "Interested-Deving-1896/Incus-Engine-Subsystem"


def safe_member(name: str) -> bool:
    path = PurePosixPath(name)
    return (
        not path.is_absolute()
        and ".." not in path.parts
        and "\x00" not in name
        and "\\" not in name
    )


def load_registry(path: Path) -> dict[str, dict[str, Any]]:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("PyYAML is required (install requirements-feeder.txt)") from exc

    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or raw.get("schema_version") != 1:
        raise ValueError("registry must be a schema_version: 1 YAML object")
    subsystem = raw.get("subsystem")
    if not isinstance(subsystem, dict):
        raise ValueError("registry subsystem must be an object")
    if subsystem.get("repository") != CANONICAL_REPOSITORY:
        raise ValueError("registry repository identity does not match the canonical subsystem")

    components = raw.get("components")
    if not isinstance(components, list):
        raise ValueError("registry components must be an array")
    result: dict[str, dict[str, Any]] = {}
    for item in components:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            raise ValueError("registry contains a malformed component")
        if item["id"] in result:
            raise ValueError(f"duplicate component id: {item['id']}")
        if not isinstance(item.get("repository"), str) or not isinstance(item.get("platform"), str):
            raise ValueError(f"registry component {item['id']!r} has invalid repository/platform")
        result[item["id"]] = item
    return result


def _schema_errors(manifest: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise RuntimeError("jsonschema is required (install requirements-feeder.txt)") from exc
    validator = Draft202012Validator(schema)
    return [
        f"manifest schema violation at {'.'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
        for error in sorted(validator.iter_errors(manifest), key=lambda item: list(map(str, item.absolute_path)))
    ]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_tar_archive(path: Path, errors: list[str]) -> None:
    if not tarfile.is_tarfile(path):
        errors.append("declared archive format is not a readable tar archive")
        return
    try:
        with tarfile.open(path, "r:*") as archive:
            for member in archive:
                if not safe_member(member.name):
                    errors.append(f"unsafe archive path: {member.name!r}")
                if member.isdev() or member.isfifo() or member.islnk() or member.issym():
                    errors.append(f"special/link archive member rejected: {member.name!r}")
    except (OSError, tarfile.TarError) as exc:
        errors.append(f"malformed tar archive: {exc}")


def verify(
    registry: dict[str, dict[str, Any]],
    manifest: dict[str, Any],
    artifact: Path,
    schema: dict[str, Any],
) -> tuple[list[str], dict[str, Any]]:
    errors = _schema_errors(manifest, schema)

    component_id = manifest.get("componentId")
    component = registry.get(component_id) if isinstance(component_id, str) else None
    if component is None:
        errors.append(f"unknown component id: {component_id!r}")
    elif component_id not in ALLOWED_COMPONENTS or component.get("platform") != "linux":
        errors.append("only the explicitly allowlisted Linux Toolkit component can feed IncusOS")

    if component and manifest.get("sourceRepository") != component.get("repository"):
        errors.append("sourceRepository does not match the canonical component registry")

    revision = manifest.get("sourceRevision")
    if not isinstance(revision, str) or not HEX40.fullmatch(revision):
        errors.append("sourceRevision must be an immutable 40-character Git commit SHA")

    target = manifest.get("target")
    if not isinstance(target, dict):
        errors.append("target must be an object")
        target = {}
    if target.get("platform") != "linux":
        errors.append("IncusOS feeder accepts Linux target artifacts only")
    if not isinstance(target.get("architecture"), str) or not target.get("architecture"):
        errors.append("target.architecture must be declared in the manifest")

    if manifest.get("kind") not in ALLOWED_KINDS:
        errors.append("unsupported artifact kind")

    payload = manifest.get("payload")
    if not isinstance(payload, dict):
        errors.append("payload must be an object")
        payload = {}
    fmt = payload.get("format")
    expected = payload.get("digest")
    size = payload.get("sizeBytes")
    if fmt not in ALLOWED_FORMATS:
        errors.append("unsupported artifact format")
    if not isinstance(expected, str) or not DIGEST.fullmatch(expected):
        errors.append("payload.digest must be a lowercase sha256 digest")

    actual_size = None
    if not artifact.is_file():
        errors.append("artifact path must identify a regular file")
    else:
        actual_size = artifact.stat().st_size
        if isinstance(size, bool) or not isinstance(size, int) or size != actual_size:
            errors.append("payload.sizeBytes does not match artifact size")
        if isinstance(expected, str) and DIGEST.fullmatch(expected):
            if expected != "sha256:" + _sha256_file(artifact):
                errors.append("payload digest mismatch")
        if fmt in ARCHIVE_FORMATS:
            _check_tar_archive(artifact, errors)

    provenance = manifest.get("provenance")
    if not isinstance(provenance, dict):
        errors.append("provenance must be an object")
        provenance = {}
    if provenance.get("repository") != manifest.get("sourceRepository") or provenance.get("commit") != revision:
        errors.append("provenance repository/commit must match the pinned source")

    license_value = manifest.get("license")
    if not isinstance(license_value, str) or not license_value.strip():
        errors.append("license metadata is required")
    if manifest.get("buildProfile") != "incus-engine-subsystem":
        errors.append("buildProfile must identify incus-engine-subsystem")

    report = {
        "accepted": not errors,
        "componentId": component_id,
        "sourceRevision": revision,
        "target": target,
        "artifact": {
            "name": artifact.name,
            "sizeBytes": actual_size,
            "sha256": expected,
        },
        "execution": "none",
        "imported": False,
        "published": False,
    }
    return errors, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True, help="local snapshot of upstream components.yml")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--schema", type=Path, default=Path(__file__).with_name("artifact-manifest.schema.json"))
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    try:
        for output_path in (args.report,):
            if output_path is not None:
                resolved_output = output_path.resolve()
                protected_inputs = (args.registry, args.manifest, args.artifact, args.schema)
                if any(resolved_output == item.resolve() for item in protected_inputs):
                    raise ValueError("--report must not overwrite the registry, manifest, artifact, or schema input")

        registry = load_registry(args.registry)
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            raise ValueError("manifest must be a JSON object")
        if not isinstance(schema, dict):
            raise ValueError("manifest schema must be a JSON object")
        errors, report = verify(registry, manifest, args.artifact, schema)
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    output = json.dumps({"report": report, "errors": errors}, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
