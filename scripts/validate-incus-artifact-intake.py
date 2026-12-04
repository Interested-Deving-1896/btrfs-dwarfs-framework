#!/usr/bin/env python3
"""Read-only admission checks for Incus Engine Subsystem Linux artifacts."""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path
from typing import Any
try:
    import yaml
except ImportError as exc:
    raise SystemExit("Install PyYAML: python3 -m pip install PyYAML") from exc

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_VALIDATOR = ROOT / "scripts" / "validate-bdfs-artifact-manifest.py"
TAR_INSPECTOR = ROOT / "scripts" / "inspect-bdfs-tar.py"
REGISTRY_REPOSITORY = "Interested-Deving-1896/Incus-Engine-Subsystem"
FULL_SHA = re.compile(r"^[0-9a-fA-F]{40}$")
SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
ALLOWED_KINDS = {"rootfs", "container-image", "vm-image"}
ALLOWED_FORMATS = {"tar", "incus-image"}

def load_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: {exc}") from exc

def regular_file(path: Path) -> bool:
    return not path.is_symlink() and path.is_file()

def registry_components(registry: Any):
    if not isinstance(registry, dict):
        return {}, ["registry: expected a YAML mapping"]
    subsystem = registry.get("subsystem")
    if not isinstance(subsystem, dict) or subsystem.get("repository") != REGISTRY_REPOSITORY:
        return {}, [f"registry.subsystem.repository: expected {REGISTRY_REPOSITORY}"]
    entries = registry.get("components")
    if not isinstance(entries, list):
        return {}, ["registry.components: expected a list"]
    indexed, errors = {}, []
    for index, item in enumerate(entries):
        if not isinstance(item, dict):
            errors.append(f"registry.components[{index}]: expected a mapping")
            continue
        component_id = item.get("id")
        if not isinstance(component_id, str) or not component_id:
            errors.append(f"registry.components[{index}].id: missing component ID")
        elif component_id in indexed:
            errors.append(f"registry.components[{index}].id: duplicate component ID {component_id}")
        else:
            indexed[component_id] = item
    return indexed, errors

def validate_intake(manifest: Any, registry: Any, lock: Any, registry_bytes: bytes, payload_path: Path):
    errors = []
    components, registry_errors = registry_components(registry)
    errors.extend(registry_errors)
    if not isinstance(lock, dict):
        return errors + ["registry-lock: expected a JSON object"]
    if lock.get("repository") != REGISTRY_REPOSITORY:
        errors.append(f"registry-lock.repository: expected {REGISTRY_REPOSITORY}")
    if not isinstance(lock.get("commit"), str) or not FULL_SHA.fullmatch(lock["commit"]):
        errors.append("registry-lock.commit: expected a full 40-character immutable commit SHA")
    registry_digest = lock.get("sha256")
    if not isinstance(registry_digest, str) or not SHA256.fullmatch(registry_digest):
        errors.append("registry-lock.sha256: expected a 64-character SHA-256 digest")
    elif hashlib.sha256(registry_bytes).hexdigest() != registry_digest.lower():
        errors.append("registry-lock.sha256: registry file checksum mismatch")
    if not isinstance(manifest, dict):
        return errors + ["manifest: expected a JSON object"]

    if manifest.get("kind") not in ALLOWED_KINDS:
        errors.append("manifest.kind: only rootfs, container-image, and vm-image are eligible")
    source = manifest.get("source")
    if not isinstance(source, dict) or source.get("adapter") != "incus-engine-subsystem":
        errors.append("manifest.source.adapter: expected incus-engine-subsystem")
        source = {}
    component_id = source.get("reference")
    component = components.get(component_id) if isinstance(component_id, str) else None
    if component is None:
        errors.append("manifest.source.reference: component ID is not present in the pinned registry")
        component = {}
    elif component.get("platform") != "linux":
        errors.append("manifest.source.reference: only registry components classified as linux are eligible")

    provenance = manifest.get("provenance")
    if not isinstance(provenance, dict):
        errors.append("manifest.provenance: immutable source provenance is required")
        provenance = {}
    if provenance.get("repository") != component.get("repository"):
        errors.append("manifest.provenance.repository: does not match the selected registry component")
    if not isinstance(provenance.get("commit"), str) or not FULL_SHA.fullmatch(provenance["commit"]):
        errors.append("manifest.provenance.commit: expected a full 40-character immutable source commit")

    platform = manifest.get("platform")
    if not isinstance(platform, dict) or str(platform.get("os", "")).lower() != "linux":
        errors.append("manifest.platform.os: only Linux artifacts are eligible")

    payload = manifest.get("payload")
    if not isinstance(payload, dict):
        errors.append("manifest.payload: payload metadata is required")
        payload = {}
    if payload.get("format") not in ALLOWED_FORMATS:
        errors.append("manifest.payload.format: expected tar or incus-image")
    digest = payload.get("digest")
    if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
        errors.append("manifest.payload.digest: a SHA-256 digest is required")
    if not regular_file(payload_path):
        errors.append("payload: must be a regular, non-symlink file")
    else:
        if payload.get("sizeBytes") != payload_path.stat().st_size:
            errors.append("manifest.payload.sizeBytes: does not match payload file")
        if isinstance(digest, str) and re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
            hasher = hashlib.sha256()
            with payload_path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    hasher.update(chunk)
            if hasher.hexdigest() != digest.split(":", 1)[1].lower():
                errors.append("manifest.payload.digest: checksum mismatch")

    security = manifest.get("security")
    if not isinstance(security, dict):
        errors.append("manifest.security: explicit security metadata is required")
    else:
        if security.get("containsSecrets") is not False:
            errors.append("manifest.security.containsSecrets: must be false")
        if security.get("containsMachineIdentity") is not False:
            errors.append("manifest.security.containsMachineIdentity: must be false")
        if security.get("hooksPresent") is True and security.get("hooksDefaultState") != "inert":
            errors.append("manifest.security: hooks must be explicitly inert")
    capabilities = manifest.get("capabilities", [])
    if not isinstance(capabilities, list) or "run-hooks" in capabilities:
        errors.append("manifest.capabilities: run-hooks is forbidden at intake")
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--registry", required=True, type=Path)
    parser.add_argument("--registry-lock", required=True, type=Path)
    parser.add_argument("--payload", required=True, type=Path)
    args = parser.parse_args()
    for label, path in (("manifest", args.manifest), ("registry", args.registry),
                        ("registry-lock", args.registry_lock), ("payload", args.payload)):
        if not regular_file(path):
            print(f"ERROR: {label}: must be a regular, non-symlink file", file=sys.stderr)
            return 2
    try:
        manifest = load_json(args.manifest)
        lock = load_json(args.registry_lock)
        registry_bytes = args.registry.read_bytes()
        registry = yaml.safe_load(registry_bytes)
    except (ValueError, OSError, yaml.YAMLError) as exc:
        print(f"ERROR: input: {exc}", file=sys.stderr)
        return 2
    errors = validate_intake(manifest, registry, lock, registry_bytes, args.payload)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    checked = subprocess.run([sys.executable, str(MANIFEST_VALIDATOR), str(args.manifest),
                              "--for-import", "--payload", str(args.payload)],
                             text=True, capture_output=True, check=False)
    if checked.returncode:
        sys.stderr.write(checked.stderr)
        return checked.returncode
    if manifest["payload"]["format"] in {"tar", "incus-image"}:
        inspected = subprocess.run([sys.executable, str(TAR_INSPECTOR), str(args.payload)],
                                   text=True, capture_output=True, check=False)
        if inspected.returncode:
            sys.stderr.write(inspected.stderr)
            return inspected.returncode
    report = {
        "result": "eligible-for-separate-intake-review",
        "component_id": manifest["source"]["reference"],
        "source_repository": manifest["provenance"]["repository"],
        "source_commit": manifest["provenance"]["commit"],
        "registry_repository": lock["repository"],
        "registry_commit": lock["commit"],
        "payload_format": manifest["payload"]["format"],
        "payload_size_bytes": manifest["payload"]["sizeBytes"],
        "payload_sha256": manifest["payload"]["digest"],
        "side_effects": False, "imported": False, "deployed": False
    }
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
