#!/usr/bin/env python3
"""Collect a local, privacy-conscious Linux Intel Xe3/Panther Lake diagnostic bundle.

The tool is read-only: it does not install packages, change kernel settings, or
upload data. Output is JSON to stdout unless --output is supplied.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import os
import platform
import re
import subprocess
from pathlib import Path
from typing import Any


def run_command(argv: list[str], timeout: int = 12) -> dict[str, Any]:
    try:
        proc = subprocess.run(argv, text=True, capture_output=True, timeout=timeout, check=False)
        return {
            "available": True,
            "returncode": proc.returncode,
            "stdout": proc.stdout.strip()[-16000:],
            "stderr": proc.stderr.strip()[-4000:],
        }
    except FileNotFoundError:
        return {"available": False, "reason": "command-not-found"}
    except subprocess.TimeoutExpired:
        return {"available": False, "reason": "timeout"}
    except OSError as exc:
        return {"available": False, "reason": type(exc).__name__}


def os_release() -> dict[str, str]:
    result: dict[str, str] = {}
    path = Path("/etc/os-release")
    if not path.exists():
        return result
    for line in path.read_text(errors="replace").splitlines():
        if "=" not in line or line.startswith("#"):
            continue
        key, value = line.split("=", 1)
        result[key] = value.strip().strip('"').strip("'")
    return result


def kernel_config() -> dict[str, Any]:
    candidates = [Path("/proc/config.gz"), Path(f"/boot/config-{platform.release()}")]
    for path in candidates:
        if not path.exists():
            continue
        if path.suffix == ".gz":
            try:
                with gzip.open(path, "rt", errors="replace") as stream:
                    text = stream.read()
            except OSError:
                continue
        else:
            text = path.read_text(errors="replace")
        keys = (
            "CONFIG_DRM=", "CONFIG_DRM_XE=", "CONFIG_DRM_I915=",
            "CONFIG_DRM_I915_FORCE_PROBE=", "CONFIG_DRM_XE_DISPLAY=",
            "CONFIG_FW_LOADER=", "CONFIG_INTEL_MEI=",
        )
        selected = [line for line in text.splitlines() if line.startswith(keys)]
        return {"source": str(path), "options": selected}
    return {"available": False, "reason": "kernel-config-not-found"}


def package_versions() -> dict[str, Any]:
    queries = [
        ["dpkg-query", "-W", "-f=${Package}=${Version}\\n",
         "linux-firmware", "mesa-vulkan-drivers", "libgl1-mesa-dri",
         "mesa-va-drivers", "intel-media-va-driver", "intel-media-va-driver-non-free",
         "intel-opencl-icd", "libze1", "libze-intel-gpu1"],
        ["rpm", "-q", "linux-firmware", "mesa-dri-drivers", "mesa-vulkan-drivers",
         "intel-media-driver", "intel-compute-runtime"],
        ["pacman", "-Q", "linux-firmware", "mesa", "vulkan-intel", "intel-media-driver"],
    ]
    for command in queries:
        result = run_command(command)
        if result.get("available"):
            return {"manager": command[0], **result}
    return {"available": False, "reason": "supported-package-manager-not-found"}


def collect() -> dict[str, Any]:
    pci = run_command(["lspci", "-Dnnk"])
    if pci.get("returncode") == 0:
        lines = pci.get("stdout", "").splitlines()
        selected: list[str] = []
        include = False
        for line in lines:
            if re.match(r"^[0-9a-fA-F]{4}:", line):
                include = bool(re.search(r"VGA compatible controller|3D controller|Display controller", line, re.I))
            if include:
                selected.append(line)
        pci["stdout"] = "\n".join(selected)
    return {
        "schema_version": 1,
        "captured_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "collection": {
            "read_only": True,
            "network_upload": False,
            "note": "Review the report before sharing; command output may reveal host configuration.",
        },
        "platform": {
            "system": platform.system(),
            "machine": platform.machine(),
            "kernel_release": platform.release(),
            "os_release": os_release(),
        },
        "graphics": {
            "display_adapters": pci,
            "xe_module": run_command(["modinfo", "xe"]),
            "xe_loaded": run_command(["lsmod"]),
            "kernel_config": kernel_config(),
            "opengl": run_command(["glxinfo", "-B"]),
            "vulkan": run_command(["vulkaninfo", "--summary"]),
            "video_acceleration": run_command(["vainfo"]),
            "intel_gpu_top": run_command(["intel_gpu_top", "--version"]),
        },
        "userspace_packages": package_versions(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write JSON to this path instead of stdout")
    args = parser.parse_args()
    report = collect()
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered)
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
