# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests for the read-only BDFS Driver Core evidence consumer."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/bdfs-driver-core-view.py"
SPEC = importlib.util.spec_from_file_location("bdfs_driver_core_view", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def fixture() -> dict:
    return {
        "schema_version": "1.0.0",
        "evidence_class": "synthetic_fixture",
        "kernel": {
            "release": "7.5.0-rc1-example",
            "source_commit": "f2ff61f518c31c511059a2891418024190ad34ae",
            "architecture": "x86_64",
            "config_sha256": "a" * 64,
        },
        "flavour": {"name": "example-only", "patch_queue_sha256": "b" * 64},
        "provenance": {
            "observed_at": "2026-12-26T00:00:00Z",
            "source_uri": "https://github.com/torvalds/linux/commit/f2ff61f518c31c511059a2891418024190ad34ae",
            "artifact_sha256": None,
        },
        "driver_override": {
            "default_policy": "per_driver_opt_in",
            "driver": "example_driver",
            "driver_opt_in": "unknown",
            "global_escape_hatch": "unknown",
            "kernel_taint": "unknown",
            "module_taint": "unknown",
        },
        "rust_driver": {
            "rust_enabled": "unknown",
            "lifecycle_api": "unknown",
            "devres_lifetime": "unknown",
        },
        "pci_sriov_vfio": {
            "rust_pci_helpers": "unknown",
            "sriov_pf_callbacks": "unknown",
            "vf_registration": "unknown",
            "typed_pf_vf_data": "unknown",
            "vf_teardown_ordering": "unknown",
            "vfio_abstractions": "unknown",
            "dma_ownership_checked": "unknown",
            "concrete_driver_support": "unknown",
        },
        "qualification": {
            "status": "indeterminate",
            "notes": ["Synthetic fixture only; not runtime or hardware evidence."],
        },
    }


class BdfsDriverCoreViewTests(unittest.TestCase):
    def test_view_is_read_only_and_preserves_unknown(self) -> None:
        view = MODULE.build_view(fixture())
        self.assertEqual(view["control_mode"], "read-only")
        self.assertFalse(view["driver_binding_supported"])
        self.assertFalse(view["sriov_control_supported"])
        self.assertFalse(view["vfio_assignment_supported"])
        self.assertEqual(view["driver_override"]["driver_opt_in"], "unknown")
        self.assertEqual(view["qualification"]["status"], "indeterminate")

    def test_global_override_taint_is_not_normalized_as_opt_in(self) -> None:
        source = fixture()
        source["driver_override"].update({
            "global_escape_hatch": "enabled",
            "kernel_taint": "tainted",
            "module_taint": "tainted",
        })
        view = MODULE.build_view(source)
        self.assertTrue(view["driver_override"]["tainted_global_override"])
        self.assertEqual(view["driver_override"]["driver_opt_in"], "unknown")

    def test_untainted_driver_opt_in_is_distinct(self) -> None:
        source = fixture()
        source["driver_override"].update({
            "driver_opt_in": "opted_in",
            "global_escape_hatch": "disabled",
            "kernel_taint": "untainted",
            "module_taint": "untainted",
        })
        view = MODULE.build_view(source)
        self.assertFalse(view["driver_override"]["tainted_global_override"])
        self.assertEqual(view["driver_override"]["driver_opt_in"], "opted_in")

    def test_invalid_override_policy_is_rejected(self) -> None:
        source = fixture()
        source["driver_override"]["default_policy"] = "allow_all"
        with self.assertRaises(ValueError):
            MODULE.build_view(source)

    def test_invalid_sha_is_rejected(self) -> None:
        source = fixture()
        source["kernel"]["source_commit"] = "main"
        with self.assertRaises(ValueError):
            MODULE.build_view(source)

    def test_unknown_pci_state_is_preserved(self) -> None:
        view = MODULE.build_view(fixture())
        self.assertEqual(view["pci_sriov_vfio"]["vf_registration"], "unknown")
        self.assertEqual(view["pci_sriov_vfio"]["concrete_driver_support"], "unknown")

    def test_invalid_qualification_is_rejected(self) -> None:
        source = fixture()
        source["qualification"]["status"] = "supported"
        with self.assertRaises(ValueError):
            MODULE.build_view(source)


if __name__ == "__main__":
    unittest.main()
