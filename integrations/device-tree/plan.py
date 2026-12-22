#!/usr/bin/env python3
"""Offline, deterministic planner for BDFS device-tree manifests."""
from __future__ import annotations
import argparse, json, re
from copy import deepcopy
from pathlib import Path
from typing import Any

API_VERSION = "bdfs.dev/v1alpha1"
KIND = "DeviceTreeBundle"
ARCHITECTURES = {"aarch64", "arm", "arm64", "riscv32", "riscv64", "x86_64"}
FORMATS = {"dts", "dtb", "dtbo"}
REQUIRED_SPEC = {"architecture", "board", "compatible", "format", "source", "kernel", "bootloaders"}
ALLOWED_TOP = {"apiVersion", "kind", "metadata", "spec"}
ALLOWED_META = {"name", "version", "description"}
ALLOWED_SPEC = REQUIRED_SPEC | {"overlays", "bindings", "provenance"}

class ManifestError(ValueError):
    pass

def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(f"{field} must be a non-empty string")
    return value.strip()

def validate_manifest(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ManifestError("manifest must be a JSON object")
    data = deepcopy(data)
    unknown, missing = set(data) - ALLOWED_TOP, ALLOWED_TOP - set(data)
    if unknown or missing:
        raise ManifestError(f"top-level keys missing={sorted(missing)} unknown={sorted(unknown)}")
    if data["apiVersion"] != API_VERSION or data["kind"] != KIND:
        raise ManifestError(f"expected {API_VERSION} {KIND}")
    meta, spec = data["metadata"], data["spec"]
    if not isinstance(meta, dict) or set(meta) - ALLOWED_META or not {"name", "version"} <= set(meta):
        raise ManifestError("metadata requires name/version and only supported metadata keys")
    if not isinstance(spec, dict):
        raise ManifestError("spec must be an object")
    missing_spec, unknown_spec = REQUIRED_SPEC - set(spec), set(spec) - ALLOWED_SPEC
    if missing_spec or unknown_spec:
        raise ManifestError(f"spec keys missing={sorted(missing_spec)} unknown={sorted(unknown_spec)}")
    _string(meta["name"], "metadata.name")
    _string(meta["version"], "metadata.version")
    if "description" in meta:
        _string(meta["description"], "metadata.description")
    architecture = _string(spec["architecture"], "spec.architecture")
    if architecture not in ARCHITECTURES:
        raise ManifestError(f"unsupported architecture: {architecture}")
    _string(spec["board"], "spec.board")
    if not isinstance(spec["format"], str) or spec["format"] not in FORMATS:
        raise ManifestError(f"unsupported format: {spec['format']}")
    _string(spec["source"], "spec.source")
    _string(spec["kernel"], "spec.kernel")
    for field in ("compatible", "bootloaders"):
        values = spec[field]
        if not isinstance(values, list) or not values or any(not isinstance(v, str) or not v.strip() for v in values):
            raise ManifestError(f"spec.{field} must be a non-empty array of strings")
        spec[field] = sorted(set(v.strip() for v in values))
    for field in ("overlays", "bindings"):
        values = spec.get(field, [])
        if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values):
            raise ManifestError(f"spec.{field} must be an array of non-empty strings")
        spec[field] = sorted(set(v.strip() for v in values))
    provenance = spec.get("provenance", {})
    if not isinstance(provenance, dict) or set(provenance) - {"upstream", "revision", "license", "sha256"}:
        raise ManifestError("spec.provenance contains unsupported fields")
    for key, value in provenance.items():
        _string(value, f"spec.provenance.{key}")
    if "sha256" in provenance and not re.fullmatch(r"[a-fA-F0-9]{64}", provenance["sha256"]):
        raise ManifestError("spec.provenance.sha256 must be a 64-character hexadecimal digest")
    return {
        "apiVersion": API_VERSION, "kind": KIND,
        "metadata": dict(sorted(meta.items())),
        "spec": {
            **{k: spec[k] for k in sorted(spec) if k not in {"compatible", "bootloaders", "overlays", "bindings", "provenance"}},
            "compatible": spec["compatible"], "bootloaders": spec["bootloaders"],
            "overlays": spec["overlays"], "bindings": spec["bindings"],
            "provenance": dict(sorted(provenance.items())),
        },
    }

def build_plan(data: Any) -> dict[str, Any]:
    manifest = validate_manifest(data)
    spec = manifest["spec"]
    return {
        "engine": "agnostic-device-tree", "apiVersion": API_VERSION,
        "bundle": manifest["metadata"]["name"], "version": manifest["metadata"]["version"],
        "target": {"architecture": spec["architecture"], "board": spec["board"],
                   "compatible": spec["compatible"], "kernel": spec["kernel"],
                   "bootloaders": spec["bootloaders"]},
        "artifacts": {"source": spec["source"], "format": spec["format"],
                      "overlays": spec["overlays"], "bindings": spec["bindings"]},
        "provenance": spec["provenance"],
        "execution": {"mode": "plan-only", "compiler_invoked": False,
                      "hardware_probed": False, "boot_media_written": False,
                      "device_flashed": False},
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        plan = build_plan(json.loads(args.manifest.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, ManifestError) as exc:
        parser.error(str(exc))
    print(json.dumps(plan, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
