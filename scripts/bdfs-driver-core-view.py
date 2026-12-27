#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Render an LKFM Driver Core capability record as a read-only BDFS view.

This consumer reads a captured JSON record only. It never probes sysfs, binds
or unbinds drivers, enables VFs, changes boot parameters, or assigns VFIO devices.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REVISION_RE = re.compile(r"^[0-9a-f]{40,64}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
OVERRIDE_STATES = {"opted_in", "not_opted_in", "unknown"}
TAINT_STATES = {"tainted", "untainted", "unknown"}
UNKNOWN_STATES = {"present", "absent", "unknown"}
QUALIFICATION_STATES = {"pass", "fail", "partial", "indeterminate"}


def require_object(value: Any, fields: set[str], name: str) -> dict[str, Any]:
    if not isinstance(value, dict) or not fields.issubset(value):
        raise ValueError(f"{name} must be an object containing {sorted(fields)}")
    return value


def validate_record(value: Any) -> dict[str, Any]:
    top = require_object(value, {
        "schema_version", "evidence_class", "kernel", "flavour", "provenance",
        "driver_override", "rust_driver", "pci_sriov_vfio", "qualification",
    }, "record")
    if top["schema_version"] != "1.0.0":
        raise ValueError("unsupported LKFM Driver Core schema_version")
    if top["evidence_class"] not in {
        "synthetic_fixture", "upstream_source", "flavour_source", "config",
        "build", "runtime_snapshot", "functional_test", "hardware_qualification",
    }:
        raise ValueError("invalid evidence_class")

    kernel = require_object(top["kernel"], {"release", "source_commit"}, "kernel")
    for field in ("release", "source_commit"):
        if not isinstance(kernel[field], str) or not kernel[field].strip():
            raise ValueError(f"kernel.{field} must be a non-empty string")
    if not REVISION_RE.fullmatch(kernel["source_commit"]):
        raise ValueError("kernel.source_commit must be an immutable Git SHA")
    if kernel.get("config_sha256") is not None and not SHA256_RE.fullmatch(kernel["config_sha256"]):
        raise ValueError("kernel.config_sha256 must be a SHA-256 digest")

    flavour = require_object(top["flavour"], {"name"}, "flavour")
    if not isinstance(flavour["name"], str) or not flavour["name"].strip():
        raise ValueError("flavour.name must be a non-empty string")

    provenance = require_object(top["provenance"], {
        "observed_at", "source_uri", "artifact_sha256",
    }, "provenance")
    for field in ("observed_at", "source_uri"):
        if not isinstance(provenance[field], str) or not provenance[field].strip():
            raise ValueError(f"provenance.{field} must be a non-empty string")
    artifact = provenance["artifact_sha256"]
    if artifact is not None and (not isinstance(artifact, str) or not SHA256_RE.fullmatch(artifact)):
        raise ValueError("provenance.artifact_sha256 must be null or a SHA-256 digest")

    override = require_object(top["driver_override"], {
        "default_policy", "driver_opt_in", "global_escape_hatch",
        "kernel_taint", "module_taint", "driver",
    }, "driver_override")
    if override["default_policy"] != "per_driver_opt_in":
        raise ValueError("unsupported driver_override default policy")
    if override["driver_opt_in"] not in OVERRIDE_STATES:
        raise ValueError("invalid driver_opt_in state")
    if override["global_escape_hatch"] not in {"enabled", "disabled", "unknown"}:
        raise ValueError("invalid global_escape_hatch state")
    if override["kernel_taint"] not in TAINT_STATES or override["module_taint"] not in TAINT_STATES:
        raise ValueError("invalid taint state")
    if not isinstance(override["driver"], str) or not override["driver"].strip():
        raise ValueError("driver_override.driver must be a non-empty string")

    rust = require_object(top["rust_driver"], {
        "rust_enabled", "lifecycle_api", "devres_lifetime",
    }, "rust_driver")
    if rust["rust_enabled"] not in {"yes", "no", "unknown"}:
        raise ValueError("invalid rust_enabled state")
    if rust["lifecycle_api"] not in {"present", "absent", "unknown"}:
        raise ValueError("invalid lifecycle_api state")
    if rust["devres_lifetime"] not in {"verified", "not_verified", "unknown"}:
        raise ValueError("invalid devres_lifetime state")

    pci = require_object(top["pci_sriov_vfio"], {
        "rust_pci_helpers", "sriov_pf_callbacks", "vf_registration",
        "typed_pf_vf_data", "vf_teardown_ordering", "vfio_abstractions",
        "dma_ownership_checked", "concrete_driver_support",
    }, "pci_sriov_vfio")
    for field in ("rust_pci_helpers", "sriov_pf_callbacks", "vf_registration",
                  "typed_pf_vf_data", "vfio_abstractions"):
        if pci[field] not in UNKNOWN_STATES:
            raise ValueError(f"invalid {field} state")
    if pci["vf_teardown_ordering"] not in {"verified", "not_verified", "unknown"}:
        raise ValueError("invalid vf_teardown_ordering state")
    if pci["dma_ownership_checked"] not in {"yes", "no", "unknown"}:
        raise ValueError("invalid dma_ownership_checked state")
    if pci["concrete_driver_support"] not in {"verified", "not_verified", "unknown"}:
        raise ValueError("invalid concrete_driver_support state")

    qualification = require_object(top["qualification"], {"status", "notes"}, "qualification")
    if qualification["status"] not in QUALIFICATION_STATES:
        raise ValueError("invalid qualification status")
    if not isinstance(qualification["notes"], list) or any(
        not isinstance(note, str) for note in qualification["notes"]
    ):
        raise ValueError("qualification.notes must be an array of strings")
    return top


def build_view(record: dict[str, Any]) -> dict[str, Any]:
    source = validate_record(record)
    override = source["driver_override"]
    # A global escape hatch is never represented as an ordinary opt-in.
    override_view = {
        "driver": override["driver"],
        "default_policy": override["default_policy"],
        "driver_opt_in": override["driver_opt_in"],
        "global_escape_hatch": override["global_escape_hatch"],
        "kernel_taint": override["kernel_taint"],
        "module_taint": override["module_taint"],
        "tainted_global_override": (
            override["global_escape_hatch"] == "enabled"
            and (override["kernel_taint"] == "tainted" or override["module_taint"] == "tainted")
        ),
    }
    return {
        "schema_version": "1.0.0",
        "evidence_class": source["evidence_class"],
        "kernel_provenance": source["kernel"],
        "flavour_provenance": source["flavour"],
        "observation_provenance": source["provenance"],
        "driver_override": override_view,
        "rust_driver": source["rust_driver"],
        "pci_sriov_vfio": source["pci_sriov_vfio"],
        "qualification": source["qualification"],
        "control_mode": "read-only",
        "driver_binding_supported": False,
        "sriov_control_supported": False,
        "vfio_assignment_supported": False,
        "boot_parameter_changes_supported": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", required=True, type=Path,
                        help="captured LKFM Driver Core capability JSON")
    parser.add_argument("--output", type=Path,
                        help="write the read-only view to this path instead of stdout")
    args = parser.parse_args()
    try:
        record = json.loads(args.record.read_text(encoding="utf-8"))
        rendered = json.dumps(build_view(record), indent=2, sort_keys=True) + "\n"
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"BDFS Driver Core view: {exc}", file=sys.stderr)
        return 2
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
