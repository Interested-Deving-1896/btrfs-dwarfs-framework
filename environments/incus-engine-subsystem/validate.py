#!/usr/bin/env python3
"""Validate the Incus Engine Subsystem BDFS environment profile offline."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
PROFILE = ROOT / "profile.json"
EXPECTED_PLATFORMS = {"linux", "android", "macos", "windows", "cross-platform"}


def validate(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if data.get("schemaVersion") != "1.0":
        errors.append("schemaVersion must be '1.0'")
    if data.get("id") != "incus-engine-subsystem":
        errors.append("unexpected profile id")
    if data.get("profileType") != "project-userspace-environment":
        errors.append("profile must be a project-userspace-environment")
    if data.get("status") != "registry-discovery-only":
        errors.append("profile must remain registry-discovery-only until builds are tested")

    source = data.get("source", {})
    if source.get("repository") != "https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem":
        errors.append("unexpected upstream repository")
    if not source.get("componentRegistry", "").endswith("/components.yml"):
        errors.append("upstream componentRegistry must reference components.yml")
    if source.get("registryAuthority") != "upstream":
        errors.append("upstream registry must remain authoritative")
    if source.get("revision") is not None or source.get("revisionStatus") != "unpinned":
        errors.append("source must remain explicitly unpinned until reviewed")

    host = data.get("hostContext", {})
    if host.get("profileId") != "kde-neon-editions":
        errors.append("Linux host context must be KDE Neon Editions")
    if host.get("compatibilityMustBeValidated") is not True:
        errors.append("host compatibility must be validated before builds")

    groups = data.get("componentGroups")
    if not isinstance(groups, list):
        errors.append("componentGroups must be an array")
        groups = []
    platforms = [group.get("platform") for group in groups if isinstance(group, dict)]
    if set(platforms) != EXPECTED_PLATFORMS or len(platforms) != len(EXPECTED_PLATFORMS):
        errors.append("componentGroups must contain each platform lane exactly once")

    capabilities = data.get("capabilities", {})
    for capability in ("prepareWorkspace", "build", "package", "import", "export",
                       "runtimeValidation", "publish", "deploy"):
        if capabilities.get(capability) is not False:
            errors.append(f"{capability} must remain disabled until implemented and tested")
    if capabilities.get("inspectProfile") is not True:
        errors.append("inspectProfile must be enabled")
    if capabilities.get("discoverUpstreamRegistry") is not True:
        errors.append("discoverUpstreamRegistry must be enabled")

    safety = data.get("safety", {})
    for flag in ("vendorComponentRepositories", "executeImportedHooks", "includeSecrets",
                 "includeMachineIdentity", "hostMutation", "instanceCreation",
                 "imagePublication"):
        if safety.get(flag) is not False:
            errors.append(f"safety invariant {flag} must remain false")
    return errors


def main() -> int:
    try:
        data = json.loads(PROFILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read profile: {exc}")
        return 1
    if not isinstance(data, dict):
        print("ERROR: profile must be a JSON object")
        return 1
    errors = validate(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Incus Engine Subsystem BDFS profile: valid (offline, discovery-only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
