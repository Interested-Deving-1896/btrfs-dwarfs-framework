"""Fail-closed offline validator; never invokes Incus or authorizes builds."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

DIGEST = re.compile(r"^[0-9a-f]{64}$")


def validate_contract(value: Any) -> list[str]:
    errors: list[str] = []
    fields = {
        "schema_version", "executor", "execution_authorized", "image", "helper",
        "guest", "isolation", "mounts", "resource_limits", "lifecycle", "job_binding",
    }
    if not isinstance(value, dict):
        return ["contract must be a JSON object"]
    if set(value) != fields:
        errors.append("contract must contain exactly the v1 fields")
    if isinstance(value.get("schema_version"), bool) or value.get("schema_version") != 1:
        errors.append("schema_version must be integer 1")
    if value.get("executor") != "incus-vm":
        errors.append("executor must be incus-vm; containers are not accepted")
    if value.get("execution_authorized") is not False:
        errors.append("qualification contract must not authorize execution")

    for section, field in (("image", "fingerprint"), ("helper", "sha256")):
        obj = value.get(section)
        if not isinstance(obj, dict) or set(obj) != {field} or not isinstance(obj.get(field), str) or not DIGEST.fullmatch(obj[field]):
            errors.append(f"{section}.{field} must be a full immutable SHA-256 identity")

    guest = value.get("guest")
    if (
        not isinstance(guest, dict) or set(guest) != {"uid", "gid"}
        or any(isinstance(guest.get(k), bool) or not isinstance(guest.get(k), int) or guest[k] < 1 for k in ("uid", "gid"))
    ):
        errors.append("guest uid and gid must be positive integers; root execution is forbidden")

    isolation = {
        "network": "none", "secrets": "none", "privileged": False,
        "nesting": False, "unconfined": False, "host_devices": [],
    }
    if value.get("isolation") != isolation:
        errors.append("isolation must deny network, secrets, privilege, nesting, unconfined mode and host devices")

    mounts = value.get("mounts")
    if not isinstance(mounts, list) or len(mounts) != 2:
        errors.append("exactly two mounts (source and output) are required")
    else:
        by_purpose: dict[str, dict[str, Any]] = {}
        for item in mounts:
            if not isinstance(item, dict) or set(item) != {"purpose", "guest_path", "read_only"}:
                errors.append("each mount must contain exactly purpose, guest_path and read_only")
                continue
            purpose = item.get("purpose")
            if not isinstance(purpose, str) or purpose not in {"source", "output"}:
                errors.append("mount purpose must be source or output")
                continue
            if purpose in by_purpose:
                errors.append(f"duplicate mount purpose: {purpose}")
                continue
            by_purpose[purpose] = item
        if set(by_purpose) != {"source", "output"}:
            errors.append("mount purposes must be exactly source and output")
        else:
            source, output = by_purpose["source"], by_purpose["output"]
            if source.get("guest_path") != "/workspace/source" or source.get("read_only") is not True:
                errors.append("source must be mounted read-only at /workspace/source")
            if output.get("guest_path") != "/workspace/output" or output.get("read_only") is not False:
                errors.append("output must be the only writable mount at /workspace/output")

    limits = value.get("resource_limits")
    bounds = {"timeout_seconds": (1, 86400), "memory_mb": (256, 1048576), "disk_mb": (1024, 1048576), "cpu_count": (1, 256)}
    if not isinstance(limits, dict) or set(limits) != set(bounds):
        errors.append("resource_limits must declare timeout_seconds, memory_mb, disk_mb and cpu_count")
    else:
        for name, (low, high) in bounds.items():
            item = limits.get(name)
            if isinstance(item, bool) or not isinstance(item, int) or not low <= item <= high:
                errors.append(f"resource_limits.{name} must be an integer in [{low}, {high}]")

    lifecycle = {"ephemeral": True, "cancel_on_timeout": True, "delete_on_exit": True, "cleanup_attestation": True}
    if value.get("lifecycle") != lifecycle:
        errors.append("lifecycle must require ephemeral VM, timeout cancellation, deletion and cleanup attestation")

    binding = value.get("job_binding")
    digests = {"job_contract_sha256", "source_manifest_sha256", "recipe_sha256", "toolchain_sha256"}
    if not isinstance(binding, dict) or set(binding) != digests | {"target_triple"}:
        errors.append("job_binding must bind job, source, recipe, toolchain and target identities")
    else:
        for name in digests:
            if not isinstance(binding.get(name), str) or not DIGEST.fullmatch(binding[name]):
                errors.append(f"job_binding.{name} must be a SHA-256 digest")
        target = binding.get("target_triple")
        if not isinstance(target, str) or not target.strip():
            errors.append("job_binding.target_triple is required")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    args = parser.parse_args()
    try:
        value = json.loads(args.contract.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"invalid contract input: {exc}", file=sys.stderr)
        return 2
    errors = validate_contract(value)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("valid qualification contract (execution remains unauthorized)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
