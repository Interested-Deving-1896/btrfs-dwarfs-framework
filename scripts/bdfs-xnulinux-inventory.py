#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Collect a read-only Linux host inventory for the BDFS xnulinux contract."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

GIB = 1024 ** 3
XNU_RESERVED_BYTES = 8 * GIB
REFERENCE_PAGE_SIZE = 4096


def read_os_release() -> str:
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return platform.system()


def read_cpu_features() -> list[str]:
    found: set[str] = set()
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if re.match(r"^(Features|flags)\s*:", line):
                found.update(line.split(":", 1)[1].strip().split())
    except OSError:
        pass
    if {"pauth", "paca", "pacg"} & found:
        found.add("FEAT_PAuth")
    return sorted(found)


def driver_for(path: Path) -> str:
    driver = path / "device/driver"
    try:
        return driver.resolve(strict=True).name
    except OSError:
        return "unknown"


def inventory_class(sys_class: str, *, skip: tuple[str, ...] = ()) -> list[dict]:
    root = Path("/sys/class") / sys_class
    if not root.is_dir():
        return []
    result = []
    for item in sorted(root.iterdir()):
        if item.name.startswith(skip):
            continue
        result.append({
            "class": sys_class,
            "identity": item.name,
            "driver": driver_for(item),
            "status": "detected",
        })
    return result


def inventory_storage() -> list[dict]:
    root = Path("/sys/block")
    if not root.is_dir():
        return []
    result = []
    for item in sorted(root.iterdir()):
        if item.name.startswith(("loop", "ram", "zram")):
            continue
        result.append({
            "class": "block",
            "identity": item.name,
            "driver": driver_for(item),
            "status": "detected",
        })
    return result


def kernel_headers(release: str) -> str:
    for candidate in (
        Path("/lib/modules") / release / "build",
        Path("/usr/src") / f"linux-headers-{release}",
    ):
        if candidate.exists():
            return str(candidate.resolve())
    return "unavailable"


def source_revision(explicit: str | None) -> str:
    if explicit:
        if len(explicit) < 7 or not re.fullmatch(r"[0-9a-fA-F]+", explicit):
            raise SystemExit("--source-revision must be a hexadecimal Git revision of at least 7 characters")
        return explicit
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit("cannot determine xnulinux source revision; pass --source-revision")


def build_profile(revision: str) -> dict:
    release = platform.release()
    page_size = os.sysconf("SC_PAGE_SIZE")
    total = os.sysconf("SC_PHYS_PAGES") * page_size
    available = os.sysconf("SC_AVPHYS_PAGES") * page_size
    headers = kernel_headers(release)
    evidence = [{
        "test": "read-only-linux-host-inventory",
        "result": "pass",
        "source_commit": revision,
        "notes": "BDFS collected host metadata and sysfs device identities; detection is not qualification.",
    }]
    evidence.append({
        "test": "matching-kernel-headers-present",
        "result": "pass" if headers != "unavailable" else "fail",
        "source_commit": revision,
        "notes": headers,
    })
    if page_size != REFERENCE_PAGE_SIZE:
        evidence.append({
            "test": "reference-page-size",
            "result": "fail",
            "source_commit": revision,
            "notes": f"Detected {page_size} bytes; reference requirement is {REFERENCE_PAGE_SIZE}.",
        })

    devices = {
        "storage": inventory_storage(),
        "network": inventory_class("net", skip=("lo",)),
        "input": inventory_class("input", skip=("input",)),
        "display": inventory_class("drm", skip=("renderD",)),
        "drm": inventory_class("drm"),
        "gpu": inventory_class("drm", skip=("renderD",)),
    }
    devices = {name: entries for name, entries in devices.items() if entries}
    architecture = platform.machine().lower()
    if architecture == "arm64":
        architecture = "aarch64"
    return {
        "schema_version": "1.0.0",
        "profile_id": f"{architecture}-{release}-{revision[:12]}",
        "host": {
            "os": platform.system(),
            "distribution": read_os_release(),
            "kernel_release": release,
            "kernel_headers": headers,
            "page_size_bytes": page_size,
        },
        "cpu": {
            "architecture": architecture or "unknown",
            "model": platform.processor() or platform.machine(),
            "endianness": sys.byteorder,
            "abi": platform.machine(),
            "features": read_cpu_features(),
        },
        "memory": {
            "total_bytes": total,
            "available_bytes": available,
            "xnu_reserved_bytes": XNU_RESERVED_BYTES,
        },
        "devices": devices,
        "xnulinux": {
            "source_revision": revision,
            "required_cpu_features": ["FEAT_PAuth"],
            "required_page_size_bytes": REFERENCE_PAGE_SIZE,
        },
        "qualification": {
            "state": "candidate",
            "observed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "evidence": evidence,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-revision", help="exact xnulinux Git revision; defaults to HEAD")
    parser.add_argument("--output", type=Path, help="write JSON to this path instead of stdout")
    args = parser.parse_args()
    rendered = json.dumps(build_profile(source_revision(args.source_revision)), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
