#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate the privileged Incus profile used by BDFS integration runners."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml


class UniqueKeyLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate mapping keys."""


def _construct_unique_mapping(loader: UniqueKeyLoader, node: yaml.MappingNode,
                              deep: bool = False) -> dict[str, Any]:
    mapping: dict[str, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise ValueError(f"duplicate YAML key: {key!r}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
)


def load_profile_text(text: str) -> dict[str, Any]:
    data = yaml.load(text, Loader=UniqueKeyLoader)
    if not isinstance(data, dict):
        raise ValueError("profile document must be a YAML mapping")
    return data


def _mapping(parent: dict[str, Any], key: str, errors: list[str]) -> dict[str, Any]:
    value = parent.get(key)
    if not isinstance(value, dict):
        errors.append(f"{key} must be a mapping")
        return {}
    return value


def _size_gb(value: Any) -> int | None:
    match = re.fullmatch(r"([1-9][0-9]*)(?:GB|GiB)", str(value))
    return int(match.group(1)) if match else None


def validate_profile(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if data.get("name") != "bdfs-privileged":
        errors.append("name must be 'bdfs-privileged'")
    if not isinstance(data.get("description"), str) or not data["description"].strip():
        errors.append("description must be a non-empty string")

    config = _mapping(data, "config", errors)
    for key in ("security.privileged", "security.nesting"):
        if str(config.get(key, "")).lower() != "true":
            errors.append(f"config.{key} must be true")

    modules = config.get("linux.kernel_modules", "")
    module_set = {item.strip() for item in str(modules).split(",") if item.strip()}
    for required in ("btrfs", "fuse", "loop", "overlay"):
        if required not in module_set:
            errors.append(f"config.linux.kernel_modules must include {required}")

    if _size_gb(config.get("limits.cpu")) is not None:
        errors.append("config.limits.cpu must be a positive integer")
    else:
        try:
            if int(config.get("limits.cpu", 0)) < 4:
                errors.append("config.limits.cpu must be at least 4")
        except (TypeError, ValueError):
            errors.append("config.limits.cpu must be a positive integer")

    memory_gb = _size_gb(config.get("limits.memory"))
    if memory_gb is None or memory_gb < 8:
        errors.append("config.limits.memory must be at least 8GB or 8GiB")

    devices = _mapping(data, "devices", errors)
    root = _mapping(devices, "root", errors)
    if root.get("type") != "disk" or root.get("path") != "/" or not root.get("pool"):
        errors.append("devices.root must be a disk at / with a pool")
    root_size = _size_gb(root.get("size"))
    if root_size is None or root_size < 40:
        errors.append("devices.root.size must be at least 40GB or 40GiB")

    dev = _mapping(devices, "dev", errors)
    if dev.get("type") != "disk" or dev.get("source") != "/dev" or dev.get("path") != "/dev":
        errors.append("devices.dev must pass /dev through to /dev")

    fuse = _mapping(devices, "fuse", errors)
    if (fuse.get("type") != "unix-char" or fuse.get("source") != "/dev/fuse"
            or fuse.get("path") != "/dev/fuse"):
        errors.append("devices.fuse must pass /dev/fuse as a unix-char device")

    eth0 = _mapping(devices, "eth0", errors)
    if (eth0.get("type") != "nic" or eth0.get("nictype") != "bridged"
            or not eth0.get("parent") or eth0.get("name") != "eth0"):
        errors.append("devices.eth0 must be a bridged NIC named eth0 with a parent")

    vendor_data = config.get("cloud-init.vendor-data")
    if not isinstance(vendor_data, str):
        errors.append("config.cloud-init.vendor-data must be a cloud-init YAML string")
    else:
        try:
            cloud = yaml.load(vendor_data, Loader=UniqueKeyLoader)
        except (yaml.YAMLError, ValueError) as exc:
            errors.append(f"cloud-init vendor data is invalid YAML: {exc}")
        else:
            if not isinstance(cloud, dict):
                errors.append("cloud-init vendor data must be a YAML mapping")
            else:
                packages = cloud.get("packages")
                if not isinstance(packages, list):
                    errors.append("cloud-init packages must be a list")
                else:
                    required_packages = {"btrfs-progs", "fuse3", "fuse-overlayfs"}
                    missing = sorted(required_packages - set(packages))
                    if missing:
                        errors.append("cloud-init packages missing: " + ", ".join(missing))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    try:
        data = load_profile_text(args.profile.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError, ValueError) as exc:
        print(f"{args.profile}: {exc}", file=sys.stderr)
        return 1

    errors = validate_profile(data)
    if errors:
        for error in errors:
            print(f"{args.profile}: error: {error}", file=sys.stderr)
        return 1
    print(f"{args.profile}: valid BDFS Incus profile contract")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
