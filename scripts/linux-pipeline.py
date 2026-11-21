#!/usr/bin/env python3
"""Validate and print a read-only plan for a BDFS Linux build pipeline.

This first adapter deliberately does not execute builds, install packages, mount
filesystems, or write to host/device state. It uses only the Python standard
library so it can run in minimal CI environments.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SUPPORTED_DISTRIBUTIONS = {"debian", "devuan", "ubuntu", "kde-neon"}
SUPPORTED_ARCHITECTURES = {"amd64", "arm64", "armhf", "i386", "riscv64"}
SUPPORTED_LIBCS = {"glibc", "musl", "bionic"}
SUPPORTED_INIT = {"systemd", "sysvinit", "openrc", "runit", "none"}
SUPPORTED_PACKAGE_MANAGERS = {"apt", "dpkg", "pacman", "dnf", "apk", "portage", "none"}
STAGE_NAMES = {
    "userspace", "kernel", "rootfs_assembly", "boot_image_assembly", "cross_compile"
}
IMMUTABLE_REF = re.compile(r"^[0-9a-f]{40}$")


class ManifestError(ValueError):
    pass


def require_mapping(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ManifestError(f"{name} must be an object")
    return value


def validate_manifest(data: Any) -> dict[str, Any]:
    root = require_mapping(data, "manifest")
    if root.get("schema_version") != 1:
        raise ManifestError("schema_version must be 1")
    pipeline = require_mapping(root.get("pipeline"), "pipeline")
    if not isinstance(pipeline.get("id"), str) or not pipeline["id"].strip():
        raise ManifestError("pipeline.id must be a non-empty string")

    target = require_mapping(pipeline.get("target"), "pipeline.target")
    host = require_mapping(pipeline.get("host"), "pipeline.host")
    if target.get("os_family") != "linux" or host.get("os_family") != "linux":
        raise ManifestError("this adapter currently supports Linux hosts and targets only")
    if target.get("distribution") not in SUPPORTED_DISTRIBUTIONS:
        raise ManifestError("unsupported target distribution")
    if target.get("architecture") not in SUPPORTED_ARCHITECTURES:
        raise ManifestError("unsupported target architecture")
    if host.get("architecture") not in SUPPORTED_ARCHITECTURES:
        raise ManifestError("unsupported host architecture")

    userspace = require_mapping(target.get("userspace"), "target.userspace")
    if userspace.get("libc") not in SUPPORTED_LIBCS:
        raise ManifestError("unsupported libc; keep glibc, musl, and Bionic distinct")
    if userspace.get("init_system") not in SUPPORTED_INIT:
        raise ManifestError("unsupported init_system")
    if userspace.get("package_manager") not in SUPPORTED_PACKAGE_MANAGERS:
        raise ManifestError("unsupported package_manager")

    stages = require_mapping(pipeline.get("stages"), "pipeline.stages")
    unknown = set(stages) - STAGE_NAMES
    if unknown:
        raise ManifestError("unknown stages: " + ", ".join(sorted(unknown)))
    if any(type(v) is not bool for v in stages.values()):
        raise ManifestError("stage selections must be booleans")
    if not stages.get("userspace", False) and not stages.get("kernel", False):
        raise ManifestError("at least one of userspace or kernel must be selected")
    if stages.get("boot_image_assembly") and not stages.get("kernel"):
        raise ManifestError("boot_image_assembly requires the kernel stage")
    if stages.get("cross_compile") and host.get("architecture") == target.get("architecture"):
        raise ManifestError("cross_compile requires different host and target architectures")

    inputs = require_mapping(pipeline.get("inputs"), "pipeline.inputs")
    revision = inputs.get("source_revision")
    if not isinstance(revision, str) or not IMMUTABLE_REF.fullmatch(revision):
        raise ManifestError("inputs.source_revision must be a full 40-character commit SHA")
    if stages.get("userspace"):
        snapshot = inputs.get("package_snapshot")
        if not isinstance(snapshot, str) or not snapshot.strip() or snapshot.startswith("REPLACE_"):
            raise ManifestError("userspace builds require an immutable package_snapshot identifier")
    toolchain = inputs.get("toolchain")
    if not isinstance(toolchain, str) or not toolchain.strip():
        raise ManifestError("inputs.toolchain must be declared")

    output = require_mapping(pipeline.get("output"), "pipeline.output")
    if output.get("format") not in {"rootfs-tar", "directory", "oci-layout"}:
        raise ManifestError("unsupported output.format")
    outdir = output.get("directory")
    if not isinstance(outdir, str) or not outdir.startswith("artifacts/"):
        raise ManifestError("output.directory must be under artifacts/")
    if ".." in Path(outdir).parts:
        raise ManifestError("output.directory must not traverse parent directories")

    safety = require_mapping(pipeline.get("safety"), "pipeline.safety")
    if safety.get("mode") != "plan-only":
        raise ManifestError("only plan-only mode is implemented in this initial adapter")
    for flag in ("allow_host_writes", "allow_device_writes", "allow_install",
                 "allow_deploy", "allow_signing", "allow_publish"):
        if safety.get(flag) is not False:
            raise ManifestError(f"safety.{flag} must be false in plan-only mode")
    return pipeline


def plan(pipeline: dict[str, Any]) -> str:
    target = pipeline["target"]
    userspace = target["userspace"]
    stages = pipeline["stages"]
    selected = [name for name, enabled in stages.items() if enabled]
    lines = [
        f"Pipeline: {pipeline['id']}",
        f"Target: {target['distribution']} {target.get('release', 'unspecified')} / {target['architecture']}",
        f"Userspace: libc={userspace['libc']}, init={userspace['init_system']}, package-manager={userspace['package_manager']}",
        f"Host: {pipeline['host']['os_family']} / {pipeline['host']['architecture']}",
        "Selected stages: " + ", ".join(selected),
        f"Source revision: {pipeline['inputs']['source_revision']}",
        f"Toolchain: {pipeline['inputs']['toolchain']}",
        f"Output: {pipeline['output']['format']} -> {pipeline['output']['directory']}",
        "Execution: NOT IMPLEMENTED (read-only plan only)",
        "Safety: host/device writes, install, deploy, signing, and publishing are disabled",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSON pipeline manifest")
    parser.add_argument("--json", action="store_true", help="print normalized pipeline JSON")
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
        pipeline = validate_manifest(data)
    except (OSError, json.JSONDecodeError, ManifestError) as exc:
        print(f"linux-pipeline: error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(pipeline, indent=2, sort_keys=True) if args.json else plan(pipeline))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
