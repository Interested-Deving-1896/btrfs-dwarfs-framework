#!/usr/bin/env python3
"""Offline, read-only verifier for Incus Engine Subsystem artifacts entering BDFS/IncusOS."""
from __future__ import annotations
import argparse, hashlib, json, os, re, stat, sys, tarfile, zipfile
from pathlib import Path, PurePosixPath
from typing import Any

ALLOWED_COMPONENTS = {"linux-toolkit"}
ALLOWED_FORMATS = {"dwarfs", "tar", "tar.gz", "oci-archive", "incus-image"}
ALLOWED_KINDS = {"rootfs", "incus-image", "filesystem-image"}
HEX40 = re.compile(r"^[0-9a-f]{40}$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")

def fail(errors: list[str], message: str) -> None:
    errors.append(message)

def safe_member(name: str) -> bool:
    p = PurePosixPath(name)
    return not p.is_absolute() and ".." not in p.parts and "\x00" not in name

def check_archive(path: Path, errors: list[str]) -> None:
    if tarfile.is_tarfile(path):
        try:
            with tarfile.open(path, "r:*") as archive:
                for member in archive.getmembers():
                    if not safe_member(member.name):
                        fail(errors, f"unsafe archive path: {member.name!r}")
                    if member.isdev() or member.isfifo() or member.islnk() or member.issym():
                        fail(errors, f"special/link archive member rejected: {member.name!r}")
        except (OSError, tarfile.TarError) as exc:
            fail(errors, f"malformed tar archive: {exc}")
    elif zipfile.is_zipfile(path):
        try:
            with zipfile.ZipFile(path) as archive:
                for member in archive.infolist():
                    if not safe_member(member.filename):
                        fail(errors, f"unsafe archive path: {member.filename!r}")
                    mode = member.external_attr >> 16
                    if stat.S_ISLNK(mode):
                        fail(errors, f"symlink archive member rejected: {member.filename!r}")
        except (OSError, zipfile.BadZipFile) as exc:
            fail(errors, f"malformed zip archive: {exc}")
    elif path.suffix in {".tar", ".gz", ".tgz", ".zip"}:
        fail(errors, "artifact has an archive extension but is not a readable archive")

def load_registry(path: Path) -> dict[str, dict[str, Any]]:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("PyYAML is required (install requirements-feeder.txt)") from exc
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or raw.get("schema_version") != 1:
        raise ValueError("registry must be a schema_version: 1 YAML object")
    subsystem = raw.get("subsystem", {})
    if subsystem.get("repository") != "Interested-Deving-1896/Incus-Engine-Subsystem":
        raise ValueError("registry repository identity does not match the canonical subsystem")
    components = raw.get("components")
    if not isinstance(components, list):
        raise ValueError("registry components must be an array")
    result: dict[str, dict[str, Any]] = {}
    for item in components:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise ValueError("registry contains a malformed component")
        if item["id"] in result:
            raise ValueError(f"duplicate component id: {item['id']}")
        result[item["id"]] = item
    return result

def verify(registry: dict[str, dict[str, Any]], manifest: dict[str, Any], artifact: Path) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    if manifest.get("schemaVersion") != "1.0": fail(errors, "schemaVersion must be 1.0")
    component_id = manifest.get("componentId")
    component = registry.get(component_id)
    if component is None: fail(errors, f"unknown component id: {component_id!r}")
    elif component_id not in ALLOWED_COMPONENTS or component.get("platform") != "linux":
        fail(errors, "only the explicitly allowlisted Linux Toolkit component can feed IncusOS")
    if component and manifest.get("sourceRepository") != component.get("repository"):
        fail(errors, "sourceRepository does not match the canonical component registry")
    revision = manifest.get("sourceRevision")
    if not isinstance(revision, str) or not HEX40.fullmatch(revision):
        fail(errors, "sourceRevision must be an immutable 40-character Git commit SHA")
    if manifest.get("target", {}).get("platform") != "linux":
        fail(errors, "IncusOS feeder accepts Linux target artifacts only")
    if not isinstance(manifest.get("target", {}).get("architecture"), str) or not manifest["target"]["architecture"]:
        fail(errors, "target.architecture must be declared in the manifest")
    if manifest.get("kind") not in ALLOWED_KINDS: fail(errors, "unsupported artifact kind")
    payload = manifest.get("payload", {})
    fmt, expected, size = payload.get("format"), payload.get("digest"), payload.get("sizeBytes")
    if fmt not in ALLOWED_FORMATS: fail(errors, "unsupported artifact format")
    if not isinstance(expected, str) or not DIGEST.fullmatch(expected): fail(errors, "payload.digest must be a lowercase sha256 digest")
    if not artifact.is_file(): fail(errors, "artifact path must identify a regular file")
    else:
        actual_size = artifact.stat().st_size
        if not isinstance(size, int) or size != actual_size: fail(errors, "payload.sizeBytes does not match artifact size")
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        if expected != "sha256:" + digest: fail(errors, "payload digest mismatch")
        if fmt in {"tar", "tar.gz", "oci-archive", "incus-image"}: check_archive(artifact, errors)
    provenance = manifest.get("provenance", {})
    if provenance.get("repository") != manifest.get("sourceRepository") or provenance.get("commit") != revision:
        fail(errors, "provenance repository/commit must match the pinned source")
    if not isinstance(manifest.get("license"), str) or not manifest["license"].strip():
        fail(errors, "license metadata is required")
    if manifest.get("buildProfile") != "incus-engine-subsystem":
        fail(errors, "buildProfile must identify incus-engine-subsystem")
    report = {"accepted": not errors, "componentId": component_id, "sourceRevision": revision,
              "target": manifest.get("target"), "artifact": {"name": artifact.name, "sizeBytes": artifact.stat().st_size if artifact.is_file() else None,
              "sha256": expected}, "execution": "none", "imported": False, "published": False}
    return errors, report

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True, help="local snapshot of upstream components.yml")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    try:
        registry = load_registry(args.registry)
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict): raise ValueError("manifest must be a JSON object")
        errors, report = verify(registry, manifest, args.artifact)
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr); return 2
    output = json.dumps({"report": report, "errors": errors}, indent=2, sort_keys=True) + "\n"
    if args.report: args.report.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if not errors else 1

if __name__ == "__main__":
    raise SystemExit(main())
