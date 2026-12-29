#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Collect a read-only, evidence-bearing CPU/GPU host inventory for BDFS AAHE.

The collector deliberately leaves NPU and TPU classification unknown. Device
presence and a bound driver are observations, not workload qualification.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import re
import sys
from pathlib import Path


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def os_distribution(root: Path) -> str:
    for line in read_text(root / "etc/os-release").splitlines():
        if line.startswith("PRETTY_NAME="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return platform.system()


def cpu_observations(root: Path) -> tuple[dict, list[dict]]:
    cpuinfo = read_text(root / "proc/cpuinfo")
    fields: dict[str, str] = {}
    flags: set[str] = set()
    processors = 0
    for line in cpuinfo.splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        lowered = key.lower()
        if lowered == "processor":
            processors += 1
        if lowered in {"model name", "hardware", "cpu implementer", "cpu part"} and key not in fields:
            fields[key] = value
        if lowered in {"flags", "features"}:
            flags.update(value.split())

    architecture = platform.machine().lower()
    if architecture == "arm64":
        architecture = "aarch64"
    capabilities = [
        {"id": f"cpu.feature.{flag}", "state": "observed", "value": True, "scope": "host-cpu"}
        for flag in sorted(flags)
    ]
    if processors:
        capabilities.append({
            "id": "cpu.logical_processor_count", "state": "observed",
            "value": processors, "unit": "logical-processors", "scope": "host-cpu",
        })

    # Report the running collector's ABI separately from target compatibility.
    import struct
    capabilities.append({
        "id": "cpu.inventory_process_abi", "state": "observed",
        "value": {"machine": architecture, "pointer_bits": struct.calcsize("P") * 8,
                  "byte_order": sys.byteorder},
        "scope": "inventory-process-only",
    })

    # Read topology only from kernel-exported sysfs attributes.
    topology_root = root / "sys/devices/system/cpu"
    package_ids: set[str] = set()
    core_pairs: set[tuple[str, str]] = set()
    topology_processors = 0
    if topology_root.is_dir():
        for cpu_path in sorted(topology_root.glob("cpu[0-9]*")):
            if not re.fullmatch(r"cpu[0-9]+", cpu_path.name):
                continue
            online = read_text(cpu_path / "online").strip()
            if online == "0":
                continue
            topology_processors += 1
            package = read_text(cpu_path / "topology/physical_package_id").strip()
            core = read_text(cpu_path / "topology/core_id").strip()
            if package:
                package_ids.add(package)
            if package and core:
                core_pairs.add((package, core))
    if topology_processors:
        capabilities.append({
            "id": "cpu.topology.online_logical_processors", "state": "observed",
            "value": topology_processors, "unit": "logical-processors", "scope": "kernel-sysfs",
        })
    if package_ids:
        capabilities.append({
            "id": "cpu.topology.package_count", "state": "observed",
            "value": len(package_ids), "unit": "packages", "scope": "kernel-sysfs",
        })
    if core_pairs:
        capabilities.append({
            "id": "cpu.topology.core_count", "state": "observed",
            "value": len(core_pairs), "unit": "cores", "scope": "kernel-sysfs",
        })

    # NUMA topology is an observation from kernel sysfs, not a memory
    # locality or performance guarantee. Missing node directories are unknown.
    node_root = root / "sys/devices/system/node"
    numa_nodes = sorted(
        path.name for path in node_root.glob("node[0-9]*")
        if re.fullmatch(r"node[0-9]+", path.name) and path.is_dir()
    ) if node_root.is_dir() else []
    if numa_nodes:
        capabilities.append({
            "id": "cpu.topology.numa_node_count", "state": "observed",
            "value": len(numa_nodes), "unit": "numa-nodes", "scope": "kernel-sysfs",
        })

    hypervisor_type = read_text(root / "sys/hypervisor/type").strip()
    if hypervisor_type:
        capabilities.append({
            "id": "cpu.virtualization.hypervisor_type", "state": "observed",
            "value": hypervisor_type, "scope": "kernel-sysfs",
        })
    elif "hypervisor" in flags:
        capabilities.append({
            "id": "cpu.virtualization.hypervisor_flag", "state": "observed",
            "value": True, "scope": "host-cpu",
        })

    device = {
        "identity": fields.get("model name") or fields.get("Hardware") or architecture or "unknown-cpu",
        "model": fields.get("model name") or fields.get("Hardware", ""),
        "class": "host-cpu", "status": "observed",
    }
    evidence_refs = ["aahe-cpu-procfs"] if cpuinfo else []
    device["evidence_refs"] = evidence_refs
    for capability in capabilities:
        # ABI/topology may be present even if /proc/cpuinfo is unavailable;
        # keep evidence references scoped to the source that actually supplied it.
        capability["evidence_refs"] = (
            ["aahe-cpu-procfs"] if capability.get("scope") == "host-cpu" and cpuinfo
            else ["aahe-cpu-sysfs"] if capability.get("scope") == "kernel-sysfs"
            else ["aahe-cpu-process"] if capability.get("scope") == "inventory-process-only"
            else []
        )
    evidence = [
        {"id": "aahe-cpu-procfs", "kind": "static-inspection",
         "method": "read /proc/cpuinfo without modifying the host",
         "result": "pass" if cpuinfo else "unknown", "observed_at": None,
         "environment": "host-procfs", "notes": "Feature flags and model strings are observations only."},
        {"id": "aahe-cpu-sysfs", "kind": "static-inspection",
         "method": "read kernel-exported CPU topology and hypervisor sysfs attributes",
         "result": "pass" if topology_processors or hypervisor_type else "unknown",
         "observed_at": None, "environment": "host-sysfs",
         "notes": "Missing topology or hypervisor attributes are not evidence of absence."},
        {"id": "aahe-cpu-process", "kind": "static-inspection",
         "method": "inspect the inventory process machine, pointer width and byte order",
         "result": "pass", "observed_at": None, "environment": "inventory-process",
         "notes": "Describes only the running collector ABI, not a target userspace ABI."},
    ]
    return ({
        "state": "observed" if cpuinfo or topology_processors else "unknown",
        "provider": "procfs-cpuinfo+kernel-sysfs",
        "devices": [device] if cpuinfo else [],
        "capabilities": capabilities,
        "evidence_refs": evidence_refs,
        "limitations": [
            "CPU flags and model strings are host observations, not proof of OS, kernel, target ABI, or workload support.",
            "The reported execution ABI describes only this inventory process.",
            "Virtual machines may expose a filtered CPU feature set; missing hypervisor indicators do not prove bare-metal execution.",
            "Topology is reported only where kernel sysfs attributes are exposed.",
        ],
    }, evidence)


def driver_name(device_path: Path) -> str:
    # DRM class entries expose the driver below their device symlink; PCI
    # device entries expose it directly on the device directory.
    for candidate in (device_path / "device/driver", device_path / "driver"):
        try:
            return candidate.resolve(strict=True).name
        except OSError:
            continue
    return "unknown"


def read_pci_identity(device_path: Path, name: str) -> dict:
    values = {}
    for key in ("vendor", "device", "class", "revision"):
        raw = read_text(device_path / f"device/{key}").strip()
        if raw:
            values[key] = raw
    result = {
        "identity": name,
        "status": "detected",
        "driver": driver_name(device_path),
    }
    if "vendor" in values:
        result["vendor_id"] = values["vendor"].removeprefix("0x")
    if "device" in values:
        result["device_id"] = values["device"].removeprefix("0x")
    if "class" in values:
        result["class"] = values["class"]
    if "revision" in values:
        result["revision"] = values["revision"]
    return result


def gpu_observations(root: Path) -> tuple[dict, list[dict]]:
    drm = root / "sys/class/drm"
    pci_root = root / "sys/bus/pci/devices"
    nodes = []
    seen_devices: set[str] = set()
    drm_count = 0
    pci_count = 0
    if drm.is_dir():
        for item in sorted(drm.iterdir()):
            if not re.fullmatch(r"(?:card[0-9]+|renderD[0-9]+)", item.name):
                continue
            try:
                device_path = (item / "device").resolve(strict=True)
                device_key = str(device_path)
            except OSError:
                device_path = item / "device"
                device_key = item.name
            if device_key in seen_devices:
                continue
            seen_devices.add(device_key)
            nodes.append(read_pci_identity(item, item.name))
            drm_count += 1

    # PCI class 0x03 is the standard display-controller class. It is a
    # conservative fallback for devices that do not expose a DRM node; it
    # does not classify vendor-specific accelerators as GPUs.
    if pci_root.is_dir():
        for item in sorted(pci_root.iterdir()):
            class_code = read_text(item / "class").strip().lower()
            if not class_code.startswith("0x03"):
                continue
            try:
                device_key = str(item.resolve(strict=True))
            except OSError:
                device_key = item.name
            if device_key in seen_devices:
                continue
            seen_devices.add(device_key)
            values = {}
            for key in ("vendor", "device", "class", "revision"):
                raw = read_text(item / key).strip()
                if raw:
                    values[key] = raw
            node = {"identity": item.name, "status": "detected",
                    "driver": driver_name(item)}
            if "vendor" in values:
                node["vendor_id"] = values["vendor"].removeprefix("0x")
            if "device" in values:
                node["device_id"] = values["device"].removeprefix("0x")
            if "class" in values:
                node["class"] = values["class"]
            if "revision" in values:
                node["revision"] = values["revision"]
            nodes.append(node)
            pci_count += 1

    evidence = [{
        "id": "aahe-gpu-sysfs-drm",
        "kind": "static-inspection",
        "method": "enumerate /sys/class/drm card and render nodes and read exposed identity/driver links",
        "result": "pass" if drm_count else "unknown",
        "observed_at": None,
        "environment": "host-sysfs",
        "notes": "DRM node presence is detection only; card/render nodes resolving to one device are deduplicated.",
    }, {
        "id": "aahe-gpu-sysfs-pci",
        "kind": "static-inspection",
        "method": "enumerate /sys/bus/pci/devices with PCI display-controller class 0x03",
        "result": "pass" if pci_count else "unknown",
        "observed_at": None,
        "environment": "host-sysfs",
        "notes": "PCI display class is a conservative non-DRM detection fallback, not proof of driver operation or compute/workload capability.",
    }]
    evidence_refs = [item["id"] for item in evidence if item["result"] == "pass"]
    for node in nodes:
        node["evidence_refs"] = [ref for ref in evidence_refs if
                                 (ref == "aahe-gpu-sysfs-drm" and node["identity"].startswith(("card", "renderD"))) or
                                 (ref == "aahe-gpu-sysfs-pci" and not node["identity"].startswith(("card", "renderD")))]
    return ({
        "state": "detected" if nodes else "unknown",
        "provider": "sysfs-drm+sysfs-pci-display-class",
        "devices": nodes,
        "capabilities": [],
        "evidence_refs": evidence_refs,
        "limitations": [
            "DRM card/render nodes and PCI display-controller class indicate device detection only, not successful driver operation or compute capability.",
            "PCI class discovery may omit non-PCI devices and does not classify vendor-specific NPU/TPU accelerators.",
        ],
    }, evidence)


def unknown_engine(name: str) -> dict:
    return {
        "state": "unknown",
        "devices": [],
        "capabilities": [],
        "limitations": [f"No authoritative {name.upper()} provider adapter is configured; no classification is inferred."],
    }


def build_profile(root: Path) -> dict:
    observed_at = dt.datetime.now(dt.timezone.utc).isoformat()
    cpu, cpu_evidence = cpu_observations(root)
    gpu, gpu_evidence = gpu_observations(root)
    evidence = cpu_evidence + gpu_evidence
    for item in evidence:
        item["observed_at"] = observed_at
    architecture = platform.machine().lower() or "unknown"
    if architecture == "arm64":
        architecture = "aarch64"
    qualification = {
        name: {"state": "unknown", "evidence_refs": []}
        for name in ("os_userspace", "kernel", "firmware_boot", "drivers", "runtime", "rootfs_image", "system")
    }
    return {
        "schema_version": "1.0.0",
        "profile_id": f"host-{architecture}-{platform.release() or 'unknown'}",
        "host": {
            "os": platform.system() or "unknown",
            "distribution": os_distribution(root),
            "release": platform.release() or "unknown",
            "architecture": architecture,
            "kernel_release": platform.release() or "unknown",
            "observed_at": observed_at,
            "collection_method": "read-only-procfs-sysfs",
        },
        "cpu": cpu,
        "gpu": gpu,
        "npu": unknown_engine("npu"),
        "tpu": unknown_engine("tpu"),
        "bdfs_qualification": qualification,
        "provider_adapters": [
            {
                "provider_id": "linux.procfs.cpu",
                "domain": "cpu",
                "interface": "/proc/cpuinfo",
                "interface_version": "linux-procfs-v1",
                "authority": "procfs",
                "execution": "in-process",
                "access": "read-only",
                "enabled": True,
                "evidence_refs": ["aahe-cpu-procfs"],
                "limitations": ["Model strings and feature flags are observations, not target qualification."],
            },
            {
                "provider_id": "linux.sysfs.cpu-topology",
                "domain": "cpu",
                "interface": "/sys/devices/system/cpu and /sys/hypervisor",
                "interface_version": "linux-sysfs-v1",
                "authority": "sysfs",
                "execution": "in-process",
                "access": "read-only",
                "enabled": True,
                "evidence_refs": ["aahe-cpu-sysfs"],
                "limitations": ["Missing attributes do not prove that a topology or hypervisor feature is absent."],
            },
            {
                "provider_id": "python.process-abi",
                "domain": "cpu",
                "interface": "Python platform and struct runtime",
                "interface_version": "python-runtime",
                "authority": "os-api",
                "execution": "in-process",
                "access": "read-only",
                "enabled": True,
                "evidence_refs": ["aahe-cpu-process"],
                "limitations": ["Describes only the collector process ABI."],
            },
            {
                "provider_id": "linux.sysfs.drm",
                "domain": "gpu",
                "interface": "/sys/class/drm",
                "interface_version": "linux-sysfs-v1",
                "authority": "sysfs",
                "execution": "in-process",
                "access": "read-only",
                "enabled": True,
                "evidence_refs": ["aahe-gpu-sysfs-drm"],
                "limitations": ["DRM node presence is detection only."],
            },
            {
                "provider_id": "linux.sysfs.pci-display",
                "domain": "gpu",
                "interface": "/sys/bus/pci/devices class 0x03",
                "interface_version": "linux-sysfs-v1",
                "authority": "sysfs",
                "execution": "in-process",
                "access": "read-only",
                "enabled": True,
                "evidence_refs": ["aahe-gpu-sysfs-pci"],
                "limitations": ["PCI display class is a detection fallback only."],
            },
        ],
        "evidence": evidence,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sys-root", type=Path, default=Path("/"),
                        help="alternate filesystem root for fixtures or controlled inventory")
    parser.add_argument("--output", type=Path, help="write JSON to this path instead of stdout")
    args = parser.parse_args(argv)
    rendered = json.dumps(build_profile(args.sys_root), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
