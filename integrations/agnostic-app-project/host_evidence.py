"""Structural-only validation for disposable Incus host capability evidence.

This module never authenticates the host, verifies signatures, provisions VMs,
or authorizes builds. A structurally valid report is not trusted evidence.
"""
import datetime
import json
import re

REQUIRED_CHECKS = {
    "incus-server-ready", "vm-driver-available", "guest-kernel-distinct",
    "storage-isolated", "network-egress-denied", "resource-limits-enforced",
    "no-host-device-mount-socket-exposure",
}
TOP = {"schema_version", "evidence_kind", "host", "captured_at", "incus",
       "capabilities", "isolation", "probe", "trust"}


def validate_host_evidence(report):
    if not isinstance(report, dict):
        raise ValueError("evidence must be an object")
    if set(report) != TOP:
        raise ValueError("evidence fields must match the versioned contract exactly")
    if report["schema_version"] != "1.0" or report["evidence_kind"] not in {"host-probe", "test-fixture"}:
        raise ValueError("unsupported evidence version or kind")
    host = report["host"]
    if not isinstance(host, dict) or set(host) != {"host_id", "architecture", "kernel_release", "incus_version"}:
        raise ValueError("invalid host identity fields")
    if any(not isinstance(v, str) or not v.strip() for v in host.values()):
        raise ValueError("host identity values must be non-empty strings")
    try:
        captured = datetime.datetime.fromisoformat(report["captured_at"].replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        raise ValueError("captured_at must be an ISO-8601 timestamp")
    if captured.tzinfo is None:
        raise ValueError("captured_at must include a timezone")
    for section, fields in {
        "incus": {"server_ready", "vm_driver", "project_isolated", "storage_pool_isolated", "network_isolated"},
        "capabilities": {"separate_guest_kernel", "hardware_virtualization", "resource_limits"},
        "isolation": {"unprivileged_guest", "no_host_devices", "no_host_mounts", "no_runtime_sockets", "no_guest_host_api", "egress_denied"},
    }.items():
        value = report[section]
        if not isinstance(value, dict) or set(value) != fields or any(value[k] is not True for k in fields):
            raise ValueError(section + " must contain only the required affirmative observations")
    probe = report["probe"]
    if not isinstance(probe, dict) or set(probe) != {"nonce", "completed", "checks"}:
        raise ValueError("invalid probe record")
    if not isinstance(probe["nonce"], str) or len(probe["nonce"]) < 16 or probe["completed"] is not True:
        raise ValueError("probe nonce or completion marker is invalid")
    if not isinstance(probe["checks"], list) or len(probe["checks"]) != len(set(probe["checks"])) or set(probe["checks"]) != REQUIRED_CHECKS:
        raise ValueError("probe checks must exactly cover all required capability checks")
    trust = report["trust"]
    if not isinstance(trust, dict) or trust != {
        "signature_status": "not-verified", "host_identity_status": "not-verified", "structural_only": True
    }:
        raise ValueError("trust fields must preserve the unverified structural-only status")
    return {
        "mode": "structural-validation-only",
        "evidence_kind": report["evidence_kind"],
        "host_identity_verified": False,
        "signature_verified": False,
        "vm_capability_verified": False,
        "build_eligible": False,
    }
