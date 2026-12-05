#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Emit a read-only inventory of declared BDFS environment profiles.

The report reads existing distribution/filesystem/kernel profile manifests.
It does not probe the host and never upgrades declared profile data into a
claim about installed, running, mounted, booted or verified capability.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts" / "bdfs-validate-manifests.py"
PROFILE_KINDS = ("distribution", "filesystem", "kernel")


class InventoryError(ValueError):
    """A profile inventory cannot be safely interpreted."""


def load_validator():
    spec = importlib.util.spec_from_file_location("bdfs_manifest_validator", VALIDATOR_PATH)
    if spec is None or spec.loader is None:
        raise InventoryError("unable to load canonical BDFS manifest validator")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_profiles(profiles_root: Path, kind: str, validator: Any) -> dict[str, dict[str, Any]]:
    directory = profiles_root / kind
    if not directory.exists():
        return {}
    if not directory.is_dir():
        raise InventoryError(f"{directory}: profile path is not a directory")
    profiles: dict[str, dict[str, Any]] = {}
    for path in sorted(directory.glob("*.json")):
        failures = validator.validate_document(path, kind)
        if failures:
            raise InventoryError("; ".join(failures))
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise InventoryError(f"{path}: cannot read profile: {exc}") from exc
        profile_id = document.get("profile_id")
        if not isinstance(profile_id, str) or not profile_id:
            raise InventoryError(f"{path}: profile_id is missing")
        if profile_id in profiles:
            raise InventoryError(f"duplicate {kind} profile_id: {profile_id}")
        profiles[profile_id] = document
    return profiles


def _target(distribution: dict[str, Any], filesystem: dict[str, Any]) -> dict[str, Any] | None:
    dist_target = {
        "distribution": distribution.get("distribution"),
        "release": distribution.get("release"),
        "architecture": distribution.get("architecture"),
        "deployment": distribution.get("deployment"),
    }
    fs_target = filesystem.get("target", {})
    for key in ("distribution", "release", "architecture", "deployment"):
        value = fs_target.get(key)
        if value is not None and dist_target.get(key) != value:
            return None
    return dist_target


def build_inventory(profiles_root: Path, source_revision: str = "unknown") -> dict[str, Any]:
    validator = load_validator()
    loaded = {
        kind: read_profiles(profiles_root, kind, validator)
        for kind in PROFILE_KINDS
    }
    all_ids = sorted(set().union(*(set(items) for items in loaded.values())))
    profiles = []
    matched = 0
    conflicts = 0
    for profile_id in all_ids:
        distribution = loaded["distribution"].get(profile_id)
        filesystem = loaded["filesystem"].get(profile_id)
        kernel = loaded["kernel"].get(profile_id)
        if distribution and filesystem:
            target = _target(distribution, filesystem)
            state = "declared" if target else "conflict"
            matched += 1
            conflicts += int(target is None)
        else:
            target = None
            state = "incomplete"
        profiles.append({
            "profile_id": profile_id,
            "profile_state": state,
            "target": target,
            "distribution_profile_present": distribution is not None,
            "filesystem_profile_present": filesystem is not None,
            "kernel_profile_present": kernel is not None,
            "package_manager": distribution.get("package_manager") if distribution else None,
            "init_system": distribution.get("init_system") if distribution else None,
            "rootfs_profile": distribution.get("rootfs_profile") if distribution else None,
            "filesystem_capabilities": {
                "btrfs": "unknown",
                "dwarfs_fuse": "unknown",
                "bdfs_kernel_blend": "unknown",
            },
            "runtime_state": "not_probed",
            "boot_state": "not_probed",
            "incus_state": "not_probed",
        })
    limitations = [
        "Only repository profile manifests were read; no live host was inspected.",
        "Declared OS, architecture and filesystem hierarchy are not proof of installed or running capability.",
        "Btrfs, DwarFS FUSE and BDFS kernel-blend capabilities remain unknown unless separately evidenced.",
        "Kernel, boot, Incus runtime, writable-state and artifact verification were not probed.",
        "No runtime activation, mount, package operation, Incus provisioning or host mutation was performed.",
    ]
    if conflicts:
        limitations.append("One or more distribution/filesystem profile pairs conflict and require review.")
    return {
        "schema_version": "1.0.0",
        "capability": "bdfs.runtime-inventory",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "source_revision": source_revision or "unknown",
        "inventory_scope": "repository_profiles_only",
        "assessment_state": "partial",
        "coverage": {
            "distribution_profiles": len(loaded["distribution"]),
            "filesystem_profiles": len(loaded["filesystem"]),
            "kernel_profiles": len(loaded["kernel"]),
            "profile_ids": len(all_ids),
            "matched_distribution_filesystem_profiles": matched,
            "profile_conflicts": conflicts,
            "live_host_probes": 0,
            "runtime_probes": 0,
            "boot_probes": 0,
            "incus_probes": 0,
            "host_mutations": 0,
            "limitations": limitations,
        },
        "profiles": profiles,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles-root", type=Path, default=ROOT / "profiles")
    parser.add_argument("--source-revision", default=os.environ.get("GITHUB_SHA", "unknown"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        report = build_inventory(args.profiles_root, args.source_revision)
    except (InventoryError, OSError, ValueError) as exc:
        print(f"bdfs-runtime-inventory: error: {exc}", file=sys.stderr)
        return 1
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
