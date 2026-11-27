#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate the tracked Incus profile used by privileged BDFS integration CI.

This is a structural check only: it does not apply the profile or contact Incus.
"""

from pathlib import Path
import sys

try:
    import yaml
except ImportError as exc:
    raise SystemExit("PyYAML is required: python3 -m pip install PyYAML") from exc

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "ci" / "incus-profile-bdfs.yaml"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"profile validation failed: {message}")


def main() -> int:
    try:
        data = yaml.safe_load(PROFILE.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise SystemExit(f"cannot read/parse {PROFILE}: {exc}") from exc

    require(isinstance(data, dict), "document must be a YAML mapping")
    require(data.get("name") == "bdfs-privileged", "name must be bdfs-privileged")

    config = data.get("config")
    require(isinstance(config, dict), "config must be a mapping")
    require(config.get("security.privileged") == "true",
            "security.privileged must be the string 'true'")
    require(config.get("security.nesting") == "true",
            "security.nesting must be the string 'true'")
    require(config.get("limits.cpu") == "4", "limits.cpu must be '4'")
    require(config.get("limits.memory") == "8GB", "limits.memory must be '8GB'")

    devices = data.get("devices")
    require(isinstance(devices, dict), "devices must be a mapping")
    require(devices.get("root", {}).get("type") == "disk",
            "root device must be a disk")
    require(devices.get("dev", {}).get("source") == "/dev",
            "dev passthrough must source /dev")
    require(devices.get("fuse", {}).get("source") == "/dev/fuse",
            "FUSE device must source /dev/fuse")
    require(devices.get("fuse", {}).get("type") == "unix-char",
            "FUSE device must be unix-char")

    print(f"Validated {PROFILE.relative_to(ROOT)} (structure only; not applied)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
