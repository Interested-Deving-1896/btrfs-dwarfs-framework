#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Render an LKFM platform-profile inventory as a read-only BDFS userspace view.

This consumer never probes or writes sysfs. LKFM remains the source of provider
discovery and build provenance; BDFS preserves each provider as an independent
userspace capability and deliberately exposes no control operation.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any

REVISION_RE = re.compile(r"^[0-9a-f]{40,64}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
PROVIDER_PATH_RE = re.compile(r"^/sys/class/platform-profile/(platform-profile-[^/]+)$")
STATUSES = {"available", "unavailable", "unsupported", "indeterminate"}
TRANSPORTS = {"acpi", "embedded-controller", "platform-specific", "software", "unknown"}


def validate_inventory(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("inventory must be a JSON object")
    required = {"schema_version", "captured_at", "kernel", "providers",
                "legacy_aggregate", "observation_status"}
    if not required.issubset(value):
        raise ValueError("inventory is missing required top-level fields")
    if value["schema_version"] != "1.0.0":
        raise ValueError("unsupported LKFM inventory schema_version")
    if not isinstance(value["captured_at"], str):
        raise ValueError("captured_at must be an ISO-8601 timestamp")
    try:
        dt.datetime.fromisoformat(value["captured_at"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("captured_at must be an ISO-8601 timestamp") from exc
    if (not isinstance(value["observation_status"], str) or
            value["observation_status"] not in {"complete", "partial", "indeterminate"}):
        raise ValueError("invalid observation_status")

    kernel = value["kernel"]
    kernel_fields = {"release", "flavour", "source_revision", "config_sha256",
                     "architecture", "artifact_sha256"}
    if not isinstance(kernel, dict) or not kernel_fields.issubset(kernel):
        raise ValueError("kernel provenance is incomplete")
    for field in ("release", "flavour", "architecture"):
        if not isinstance(kernel[field], str) or not kernel[field].strip():
            raise ValueError(f"kernel.{field} must be a non-empty string")
    if not isinstance(kernel["source_revision"], str) or not REVISION_RE.fullmatch(kernel["source_revision"]):
        raise ValueError("kernel.source_revision must be an immutable Git SHA")
    for field in ("config_sha256", "artifact_sha256"):
        if not isinstance(kernel[field], str) or not SHA256_RE.fullmatch(kernel[field]):
            raise ValueError(f"kernel.{field} must be a SHA-256 digest")

    legacy = value["legacy_aggregate"]
    if not isinstance(legacy, dict) or not isinstance(legacy.get("present"), bool):
        raise ValueError("legacy_aggregate.present must be boolean")
    if legacy.get("enabled") is not None and not isinstance(legacy["enabled"], bool):
        raise ValueError("legacy_aggregate.enabled must be boolean or null")

    providers = value["providers"]
    if not isinstance(providers, list):
        raise ValueError("providers must be an array")
    seen: set[str] = set()
    for provider in providers:
        if not isinstance(provider, dict):
            raise ValueError("each provider must be an object")
        fields = {"provider_id", "sysfs_path", "name", "choices", "profile",
                  "transport", "status"}
        if not fields.issubset(provider):
            raise ValueError("provider is missing required fields")
        provider_id = provider["provider_id"]
        if not isinstance(provider_id, str) or not provider_id:
            raise ValueError("provider_id must be a non-empty string")
        sysfs_path = provider["sysfs_path"]
        match = PROVIDER_PATH_RE.fullmatch(sysfs_path) if isinstance(sysfs_path, str) else None
        if not match or match.group(1) != provider_id:
            raise ValueError("provider_id and canonical sysfs_path do not match")
        if provider_id in seen:
            raise ValueError("duplicate provider_id")
        seen.add(provider_id)
        if provider["name"] is not None and not isinstance(provider["name"], str):
            raise ValueError("provider name must be string or null")
        choices = provider["choices"]
        if (not isinstance(choices, list) or
                any(not isinstance(item, str) or not item for item in choices) or
                len(choices) != len(set(choices))):
            raise ValueError("provider choices must be unique non-empty strings")
        if provider["profile"] is not None and not isinstance(provider["profile"], str):
            raise ValueError("provider profile must be string or null")
        if (not isinstance(provider["transport"], str) or
                provider["transport"] not in TRANSPORTS):
            raise ValueError("provider transport is invalid")
        if not isinstance(provider["status"], str) or provider["status"] not in STATUSES:
            raise ValueError("provider status is invalid")
    return value


def build_view(inventory: dict[str, Any]) -> dict[str, Any]:
    source = validate_inventory(inventory)
    providers = []
    for item in source["providers"]:
        matches = item["profile"] is not None and item["profile"] in item["choices"]
        # A provider without an observed current value is not a confirmed
        # available selection; preserve uncertainty rather than implying one.
        status = item["status"] if matches else "indeterminate"
        providers.append({
            "provider_id": item["provider_id"],
            "name": item["name"],
            "choices": list(item["choices"]),
            "current_profile": item["profile"],
            "transport": item["transport"],
            "status": status,
            "profile_matches_choices": matches,
            "sysfs_path": item["sysfs_path"],
        })
    return {
        "schema_version": "1.0.0",
        "captured_at": source["captured_at"],
        "kernel_provenance": source["kernel"],
        "providers": providers,
        "legacy_aggregate": source["legacy_aggregate"],
        "observation_status": source["observation_status"],
        "control_mode": "read-only",
        "profile_writes_supported": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", required=True, type=Path,
                        help="LKFM platform-profile inventory JSON")
    parser.add_argument("--output", type=Path,
                        help="write the BDFS userspace view to this path instead of stdout")
    args = parser.parse_args()
    try:
        source = json.loads(args.inventory.read_text(encoding="utf-8"))
        rendered = json.dumps(build_view(source), indent=2, sort_keys=True) + "\n"
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"BDFS platform-profile view: {exc}", file=sys.stderr)
        return 2
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
