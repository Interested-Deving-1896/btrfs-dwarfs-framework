#!/usr/bin/env python3
"""Resolve AIE target requests against explicitly verified BDFS environments.

This is an offline, read-only resolver. It never probes the host, mounts a
filesystem, imports an image, contacts Incus, or starts a workload.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

_SHA = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_SHA256 = re.compile(r"^sha256:[0-9a-f]{64}$")
_REQUIRED_REQUEST = {
    "schema_version", "target_id", "os", "architecture", "abi", "libc",
    "userspace", "execution_mode", "required_capabilities", "resources",
    "provenance",
}


class ResolutionError(ValueError):
    """Raised when request or catalog data is malformed."""


def _is_int(value: Any, minimum: int, maximum: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and minimum <= value <= maximum


def _string(value: Any, field: str, maximum: int = 512) -> str:
    if not isinstance(value, str) or not value or len(value) > maximum:
        raise ResolutionError(f"{field} must be a non-empty string of at most {maximum} characters")
    return value


def _object(value: Any, field: str, required: set[str], allowed: set[str] | None = None) -> dict:
    if not isinstance(value, dict):
        raise ResolutionError(f"{field} must be an object")
    allowed = required if allowed is None else allowed
    missing, extra = required - value.keys(), value.keys() - allowed
    if missing or extra:
        raise ResolutionError(f"{field} has invalid fields (missing={sorted(missing)}, extra={sorted(extra)})")
    return value


def validate_request(request: Any) -> dict:
    target = _object(request, "target", _REQUIRED_REQUEST,
                     _REQUIRED_REQUEST | {"image_format_preferences"})
    if target["schema_version"] != 1 or isinstance(target["schema_version"], bool):
        raise ResolutionError("target.schema_version must be integer 1")
    _string(target["target_id"], "target.target_id", 128)
    os_data = _object(target["os"], "target.os", {"id", "version"})
    _string(os_data["id"], "target.os.id", 64)
    _string(os_data["version"], "target.os.version", 64)
    _string(target["architecture"], "target.architecture", 64)
    _string(target["abi"], "target.abi", 64)
    libc = _object(target["libc"], "target.libc", {"name"}, {"name", "version"})
    _string(libc["name"], "target.libc.name", 64)
    if "version" in libc:
        _string(libc["version"], "target.libc.version", 64)
    userspace = _object(target["userspace"], "target.userspace", {"provider", "id"}, {"provider", "id", "revision"})
    for key in ("provider", "id"):
        _string(userspace[key], f"target.userspace.{key}", 128)
    if "revision" in userspace:
        _string(userspace["revision"], "target.userspace.revision", 128)
    if (not isinstance(target["execution_mode"], str) or
            target["execution_mode"] not in {"native", "cross_compiled", "emulated", "virtual_machine"}):
        raise ResolutionError("target.execution_mode is unsupported")
    capabilities = target["required_capabilities"]
    if not isinstance(capabilities, list) or any(not isinstance(x, str) or not x for x in capabilities):
        raise ResolutionError("target.required_capabilities must be an array of non-empty strings")
    if len(capabilities) != len(set(capabilities)):
        raise ResolutionError("target.required_capabilities must be unique")
    resources = _object(target["resources"], "target.resources", {"cpu", "memory_mib", "disk_gib"})
    bounds = {"cpu": (1, 256), "memory_mib": (256, 1048576), "disk_gib": (1, 65536)}
    for key, (low, high) in bounds.items():
        if not _is_int(resources[key], low, high):
            raise ResolutionError(f"target.resources.{key} is outside supported bounds")
    provenance = _object(target["provenance"], "target.provenance",
                         {"source_repository", "source_commit", "source_digest"})
    _string(provenance["source_repository"], "target.provenance.source_repository")
    if not isinstance(provenance["source_commit"], str) or not _SHA.fullmatch(provenance["source_commit"]):
        raise ResolutionError("target.provenance.source_commit must be a full Git object ID")
    if not isinstance(provenance["source_digest"], str) or not _SHA256.fullmatch(provenance["source_digest"]):
        raise ResolutionError("target.provenance.source_digest must be a SHA-256 digest")
    if "image_format_preferences" in target:
        formats = target["image_format_preferences"]
        if not isinstance(formats, list) or any(not isinstance(x, str) or not x for x in formats):
            raise ResolutionError("target.image_format_preferences must be an array of non-empty strings")
        if len(formats) != len(set(formats)):
            raise ResolutionError("target.image_format_preferences must be unique")
    return target


def _environment_matches(target: dict, environment: dict) -> tuple[bool, str | None]:
    if environment.get("verified") is not True:
        return False, "environment_not_verified"
    if environment.get("available") is not True:
        return False, "environment_not_available"
    for key in ("os", "architecture", "abi", "libc", "userspace"):
        if environment.get(key) != target.get(key):
            return False, f"environment_{key}_mismatch"
    modes = environment.get("execution_modes")
    if not isinstance(modes, list) or any(not isinstance(x, str) for x in modes):
        return False, "execution_modes_invalid"
    if len(modes) != len(set(modes)):
        return False, "execution_modes_invalid"
    if target["execution_mode"] not in modes:
        return False, "execution_mode_unavailable"
    supported = environment.get("capabilities")
    if (not isinstance(supported, list) or
            any(not isinstance(x, str) or not x for x in supported) or
            len(supported) != len(set(supported))):
        return False, "capabilities_invalid"
    if not set(target["required_capabilities"]).issubset(supported):
        return False, "required_capability_unavailable"
    image = environment.get("image")
    if not isinstance(image, dict) or set(image) != {"fingerprint", "format"}:
        return False, "verified_image_missing"
    fingerprint = image.get("fingerprint")
    if not isinstance(fingerprint, str) or not _SHA256.fullmatch(fingerprint):
        return False, "image_fingerprint_invalid"
    image_format = image.get("format")
    if not isinstance(image_format, str) or not image_format:
        return False, "image_format_invalid"
    preferences = target.get("image_format_preferences", [])
    if preferences and image_format not in preferences:
        return False, "image_format_unavailable"
    return True, None


def resolve_target(request: Any, catalog: Any) -> dict:
    """Return a deterministic resolution result; never perform side effects."""
    target = validate_request(request)
    catalog_obj = _object(catalog, "catalog", {"schema_version", "environments"})
    if catalog_obj["schema_version"] != 1 or isinstance(catalog_obj["schema_version"], bool):
        raise ResolutionError("catalog.schema_version must be integer 1")
    environments = catalog_obj["environments"]
    if not isinstance(environments, list):
        raise ResolutionError("catalog.environments must be an array")
    seen: set[str] = set()
    matches: list[dict] = []
    rejection_reasons: list[str] = []
    for index, environment in enumerate(environments):
        item = _object(environment, f"catalog.environments[{index}]",
                       {"environment_id", "digest", "verified", "available", "os",
                        "architecture", "abi", "libc", "userspace", "execution_modes",
                        "capabilities", "image"})
        environment_id = _string(item["environment_id"], f"environment[{index}].environment_id", 128)
        if environment_id in seen:
            raise ResolutionError(f"duplicate environment_id: {environment_id}")
        seen.add(environment_id)
        if not isinstance(item["digest"], str) or not _SHA256.fullmatch(item["digest"]):
            raise ResolutionError(f"environment[{index}].digest must be a SHA-256 digest")
        matched, reason = _environment_matches(target, item)
        if matched:
            matches.append(item)
        elif reason:
            rejection_reasons.append(reason)
    if len(matches) == 0:
        return {
            "schema_version": 1, "decision": "unavailable", "side_effects": False,
            "target_id": target["target_id"],
            "reason": "no_verified_compatible_environment",
            "rejection_reasons": sorted(set(rejection_reasons)),
            "target_descriptor": None, "environment": None,
        }
    if len(matches) != 1:
        return {
            "schema_version": 1, "decision": "ambiguous", "side_effects": False,
            "target_id": target["target_id"], "reason": "multiple_verified_environments_match",
            "matching_environment_ids": sorted(item["environment_id"] for item in matches),
            "target_descriptor": None, "environment": None,
        }
    selected = matches[0]
    return {
        "schema_version": 1, "decision": "resolved", "side_effects": False,
        "target_id": target["target_id"], "reason": "single_verified_environment_match",
        "target_descriptor": target,
        "environment": {
            "environment_id": selected["environment_id"],
            "environment_digest": selected["digest"],
            "image_fingerprint": selected["image"]["fingerprint"],
            "image_format": selected["image"].get("format"),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path, help="AIE target descriptor JSON")
    parser.add_argument("catalog", type=Path, help="BDFS verified environment catalog JSON")
    args = parser.parse_args()
    try:
        request = json.loads(args.request.read_text(encoding="utf-8"))
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        result = resolve_target(request, catalog)
    except (OSError, json.JSONDecodeError, ResolutionError) as exc:
        print(json.dumps({"decision": "rejected", "side_effects": False, "reason": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["decision"] == "resolved" else 1


if __name__ == "__main__":
    raise SystemExit(main())
