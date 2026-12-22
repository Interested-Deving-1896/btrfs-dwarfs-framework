#!/usr/bin/env python3
"""Build deterministic, offline BDFS plans for the AppScale reference adapter.

This module does not execute application code, inspect source directories, contact
providers, provision infrastructure, or deploy an AppScale service.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

API_VERSION = "bdfs.appscale/v1alpha1"
KIND = "Application"
REFERENCE_RUNTIMES = ("go", "java", "php", "python")


class ManifestError(ValueError):
    """Raised when a manifest does not satisfy the offline contract."""


def _require_object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ManifestError(f"{label} must be an object")
    return value


def _require_nonempty_string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(f"{label} must be a non-empty string")
    return value.strip()


def validate_manifest(document: Any) -> dict[str, Any]:
    """Validate and normalize the deliberately small v1alpha1 manifest."""
    root = _require_object(document, "manifest")
    if root.get("apiVersion") != API_VERSION:
        raise ManifestError(f"apiVersion must be {API_VERSION}")
    if root.get("kind") != KIND:
        raise ManifestError(f"kind must be {KIND}")

    metadata = _require_object(root.get("metadata"), "metadata")
    spec = _require_object(root.get("spec"), "spec")
    name = _require_nonempty_string(metadata.get("name"), "metadata.name")
    runtime = _require_object(spec.get("runtime"), "spec.runtime")
    runtime_name = _require_nonempty_string(runtime.get("name"), "spec.runtime.name").lower()
    runtime_version = _require_nonempty_string(runtime.get("version"), "spec.runtime.version")
    source = _require_object(spec.get("source"), "spec.source")
    source_path = _require_nonempty_string(source.get("path"), "spec.source.path")

    entrypoint = spec.get("entrypoint")
    if entrypoint is not None:
        entrypoint = _require_nonempty_string(entrypoint, "spec.entrypoint")

    capabilities = spec.get("capabilities", [])
    if not isinstance(capabilities, list) or any(
        not isinstance(item, str) or not item.strip() for item in capabilities
    ):
        raise ManifestError("spec.capabilities must be an array of non-empty strings")

    return {
        "name": name,
        "runtime": {"name": runtime_name, "version": runtime_version},
        "source": {"path": source_path},
        "entrypoint": entrypoint,
        "capabilities": sorted({item.strip() for item in capabilities}),
    }


def build_plan(document: Any, profile: str = "appscale-legacy-reference") -> dict[str, Any]:
    """Return a stable plan; no runtime or provider operation is performed."""
    normalized = validate_manifest(document)
    profile = _require_nonempty_string(profile, "profile")
    runtime_name = normalized["runtime"]["name"]
    return {
        "apiVersion": API_VERSION,
        "kind": "ApplicationPlan",
        "adapter": "appscale-reference",
        "profile": profile,
        "application": normalized["name"],
        "runtime": normalized["runtime"],
        "source": normalized["source"],
        "entrypoint": normalized["entrypoint"],
        "capabilityReport": {
            "requested": normalized["capabilities"],
            "historicallyAdvertisedRuntimes": list(REFERENCE_RUNTIMES),
            "runtimeListedInReferenceReadme": runtime_name in REFERENCE_RUNTIMES,
            "verification": "required",
            "unverifiedCapabilities": normalized["capabilities"],
            "unsupportedCapabilities": [],
        },
        "execution": {
            "mode": "offline-plan-only",
            "performed": False,
            "deploymentAuthorized": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSON application manifest")
    parser.add_argument("--profile", default="appscale-legacy-reference")
    args = parser.parse_args(argv)
    try:
        with args.manifest.open("r", encoding="utf-8") as handle:
            document = json.load(handle)
        plan = build_plan(document, args.profile)
    except (OSError, json.JSONDecodeError, ManifestError) as error:
        print(f"appscale-plan: {error}", file=sys.stderr)
        return 2
    json.dump(plan, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
