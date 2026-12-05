#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Create an offline-only BDFS parallel-runtime and runtime-chainload plan.

This tool validates declared BDFS runtime descriptors and emits a plan. It
never mounts filesystems, starts runtimes, provisions Incus, changes kernels,
or modifies boot state.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

PROFILES = {"full-linux", "userspace-fuse", "artifact-only"}
RUNTIME_CLASSES = {"workspace", "container", "vm", "boot-environment", "artifact"}
DIGEST = re.compile(r"^[a-f0-9]{64}$")
REVISION = re.compile(r"^[A-Za-z0-9._+-]{7,128}$")


class RuntimePlanError(ValueError):
    """A runtime descriptor or transition is unsafe or incompatible."""


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RuntimePlanError(f"{field} must be a non-empty string")
    return value.strip()


def _validate_runtime(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise RuntimePlanError("runtime entries must be objects")
    runtime_id = _required_text(item.get("runtime_id"), "runtime_id")
    profile = item.get("profile_id")
    if profile not in PROFILES:
        raise RuntimePlanError(f"runtime {runtime_id}: unsupported profile_id")
    runtime_class = item.get("runtime_class")
    if runtime_class not in RUNTIME_CLASSES:
        raise RuntimePlanError(f"runtime {runtime_id}: unsupported runtime_class")
    revision = _required_text(item.get("revision"), f"{runtime_id}.revision")
    if not REVISION.fullmatch(revision):
        raise RuntimePlanError(f"runtime {runtime_id}: invalid immutable revision")
    architecture = _required_text(item.get("architecture"), f"{runtime_id}.architecture")
    abi = _required_text(item.get("abi"), f"{runtime_id}.abi")
    os_family = _required_text(item.get("os_family"), f"{runtime_id}.os_family").lower()
    capabilities = item.get("capabilities", [])
    if not isinstance(capabilities, list) or any(not isinstance(x, str) for x in capabilities):
        raise RuntimePlanError(f"runtime {runtime_id}: capabilities must be strings")
    capabilities = set(capabilities)
    kernel_family = item.get("kernel_family")
    kernel_abi = item.get("kernel_abi")
    if profile == "full-linux":
        if os_family != "linux" or kernel_family != "linux":
            raise RuntimePlanError(f"runtime {runtime_id}: full-linux requires a Linux OS and kernel")
        required = {"btrfs", "dwarfs_fuse", "bdfs_kernel_blend"}
        if not required <= capabilities:
            raise RuntimePlanError(f"runtime {runtime_id}: full-linux missing {sorted(required - capabilities)}")
    elif profile == "userspace-fuse":
        if "dwarfs_fuse" not in capabilities or "bdfs_kernel_blend" in capabilities:
            raise RuntimePlanError(
                f"runtime {runtime_id}: userspace-fuse requires DwarFS FUSE and cannot claim BDFS kernel blend"
            )
    else:
        if runtime_class != "artifact":
            raise RuntimePlanError(f"runtime {runtime_id}: artifact-only must use runtime_class=artifact")
        if not isinstance(item.get("artifact_sha256"), str) or not DIGEST.fullmatch(item["artifact_sha256"]):
            raise RuntimePlanError(f"runtime {runtime_id}: artifact-only requires a SHA-256 artifact digest")
    if runtime_class == "artifact" and profile != "artifact-only":
        raise RuntimePlanError(f"runtime {runtime_id}: artifact runtime must use artifact-only profile")
    writable_state = item.get("writable_state_id")
    if writable_state is not None:
        writable_state = _required_text(writable_state, f"{runtime_id}.writable_state_id")
    sharing = item.get("shared_writable_state")
    if sharing is not None:
        if not isinstance(sharing, dict):
            raise RuntimePlanError(f"runtime {runtime_id}: shared_writable_state must be an object")
        sharing = {
            "group_id": _required_text(sharing.get("group_id"), f"{runtime_id}.shared_writable_state.group_id"),
            "contract_ref": _required_text(sharing.get("contract_ref"), f"{runtime_id}.shared_writable_state.contract_ref"),
        }
    return {
        "runtime_id": runtime_id, "profile_id": profile, "runtime_class": runtime_class,
        "revision": revision, "architecture": architecture, "abi": abi,
        "os_family": os_family, "kernel_family": kernel_family, "kernel_abi": kernel_abi,
        "capabilities": sorted(capabilities), "writable_state_id": writable_state,
        "shared_writable_state": sharing, "artifact_sha256": item.get("artifact_sha256"),
    }


def _check_parallel_state(runtimes: list[dict[str, Any]]) -> None:
    seen: dict[str, dict[str, Any]] = {}
    for runtime in runtimes:
        state_id = runtime["writable_state_id"]
        if not state_id:
            continue
        previous = seen.get(state_id)
        if previous is None:
            seen[state_id] = runtime
            continue
        left = previous["shared_writable_state"]
        right = runtime["shared_writable_state"]
        if not left or not right or left != right:
            raise RuntimePlanError(
                f"parallel runtimes {previous['runtime_id']} and {runtime['runtime_id']} "
                f"share writable state {state_id!r} without the same explicit sharing contract"
            )


def _validate_handoffs(runtimes: dict[str, dict[str, Any]], handoffs: Any, max_hops: Any) -> list[dict[str, str]]:
    if isinstance(max_hops, bool) or not isinstance(max_hops, int) or not 1 <= max_hops <= 16:
        raise RuntimePlanError("max_hops must be an integer from 1 to 16")
    if not isinstance(handoffs, list):
        raise RuntimePlanError("handoffs must be an array")
    graph: dict[str, list[str]] = {key: [] for key in runtimes}
    normalized = []
    for index, edge in enumerate(handoffs):
        if not isinstance(edge, dict):
            raise RuntimePlanError("handoff entries must be objects")
        source = _required_text(edge.get("source_runtime_id"), f"handoffs[{index}].source_runtime_id")
        target = _required_text(edge.get("target_runtime_id"), f"handoffs[{index}].target_runtime_id")
        if source not in runtimes or target not in runtimes or source == target:
            raise RuntimePlanError(f"handoff {index}: unknown or identical source/target runtime")
        before, after = runtimes[source], runtimes[target]
        if before["architecture"] != after["architecture"] or before["abi"] != after["abi"]:
            raise RuntimePlanError(f"handoff {index}: architecture or userspace ABI mismatch")
        if before["kernel_family"] != after["kernel_family"]:
            raise RuntimePlanError(f"handoff {index}: kernel-family mismatch")
        if before["kernel_abi"] != after["kernel_abi"]:
            raise RuntimePlanError(f"handoff {index}: kernel ABI mismatch")
        if not REVISION.fullmatch(str(edge.get("source_revision", ""))) or edge["source_revision"] != before["revision"]:
            raise RuntimePlanError(f"handoff {index}: source revision is not pinned to the descriptor")
        if not REVISION.fullmatch(str(edge.get("target_revision", ""))) or edge["target_revision"] != after["revision"]:
            raise RuntimePlanError(f"handoff {index}: target revision is not pinned to the descriptor")
        target_digest = after["artifact_sha256"]
        supplied_digest = edge.get("target_artifact_sha256")
        if not target_digest or supplied_digest != target_digest or not DIGEST.fullmatch(str(supplied_digest)):
            raise RuntimePlanError(f"handoff {index}: target artifact digest mismatch or missing")
        phase = edge.get("phase", "userspace")
        if phase != "userspace":
            raise RuntimePlanError("this implementation supports userspace/runtime handoff only")
        graph[source].append(target)
        normalized.append({
            "source_runtime_id": source, "target_runtime_id": target,
            "source_revision": before["revision"], "target_revision": after["revision"],
            "target_artifact_sha256": target_digest, "phase": "userspace",
            "host_boot_mutation": "disabled", "activation_enabled": "false",
        })
    visiting: set[str] = set()
    visited: set[str] = set()

    def walk(node: str, depth: int) -> None:
        if depth > max_hops:
            raise RuntimePlanError("runtime chainload exceeds max_hops")
        if node in visiting:
            raise RuntimePlanError("runtime chainload graph contains a cycle")
        if node in visited:
            return
        visiting.add(node)
        for child in sorted(graph[node]):
            walk(child, depth + 1)
        visiting.remove(node)
        visited.add(node)

    for node in sorted(graph):
        walk(node, 0)
    return sorted(normalized, key=lambda edge: (edge["source_runtime_id"], edge["target_runtime_id"]))


def build_plan(document: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(document, dict) or document.get("schema_version") != "1.0":
        raise RuntimePlanError("schema_version must be '1.0'")
    operation_id = _required_text(document.get("operation_id"), "operation_id")
    max_parallelism = document.get("max_parallelism")
    if isinstance(max_parallelism, bool) or not isinstance(max_parallelism, int) or not 1 <= max_parallelism <= 64:
        raise RuntimePlanError("max_parallelism must be an integer from 1 to 64")
    raw = document.get("runtimes")
    if not isinstance(raw, list) or not raw:
        raise RuntimePlanError("runtimes must be a non-empty array")
    runtimes = [_validate_runtime(item) for item in raw]
    ids = [item["runtime_id"] for item in runtimes]
    if len(ids) != len(set(ids)):
        raise RuntimePlanError("runtime_id values must be unique")
    _check_parallel_state(runtimes)
    if len(runtimes) > max_parallelism:
        raise RuntimePlanError("runtime count exceeds max_parallelism")
    by_id = {item["runtime_id"]: item for item in runtimes}
    handoffs = _validate_handoffs(by_id, document.get("handoffs", []), document.get("max_hops", 4))
    canonical = json.dumps({"operation_id": operation_id, "runtimes": runtimes,
                            "handoffs": handoffs}, sort_keys=True, separators=(",", ":"))
    return {
        "schema_version": "1.0",
        "operation_id": operation_id,
        "plan_id": "bdfs-runtime-" + hashlib.sha256(canonical.encode()).hexdigest()[:20],
        "plan_only": True,
        "activation_enabled": False,
        "host_mutation_enabled": False,
        "incus_provisioning_enabled": False,
        "max_parallelism": max_parallelism,
        "parallel_runtime_ids": sorted(ids),
        "handoffs": handoffs,
        "runtime_profiles": {key: value["profile_id"] for key, value in sorted(by_id.items())},
        "limitations": [
            "Runtime descriptors are declared inputs; no live host or kernel capability is inferred.",
            "No runtime is started, mounted, installed, provisioned, booted or chainloaded.",
            "Bootloader, EFI, firmware and kernel activation are outside this userspace-only plan.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        document = json.loads(args.input.read_text(encoding="utf-8"))
        result = build_plan(document)
        payload = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.write_text(payload, encoding="utf-8")
        else:
            sys.stdout.write(payload)
    except (OSError, json.JSONDecodeError, RuntimePlanError) as exc:
        print(f"bdfs-runtime-plan: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
