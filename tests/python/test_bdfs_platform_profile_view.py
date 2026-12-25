# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests for the read-only BDFS platform-profile inventory view."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/bdfs-platform-profile-view.py"
SPEC = importlib.util.spec_from_file_location("bdfs_platform_profile_view", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def fixture() -> dict:
    return {
        "schema_version": "1.0.0",
        "captured_at": "2026-12-24T12:00:00Z",
        "kernel": {
            "release": "7.5.0-test",
            "flavour": "fixture",
            "source_revision": "0123456789abcdef0123456789abcdef01234567",
            "config_sha256": "a" * 64,
            "architecture": "x86_64",
            "artifact_sha256": "b" * 64,
        },
        "providers": [
            {
                "provider_id": "platform-profile-0",
                "sysfs_path": "/sys/class/platform-profile/platform-profile-0",
                "name": "Example ACPI provider",
                "choices": ["low-power", "balanced"],
                "profile": "balanced",
                "transport": "acpi",
                "status": "available",
            },
            {
                "provider_id": "platform-profile-1",
                "sysfs_path": "/sys/class/platform-profile/platform-profile-1",
                "name": "Example EC provider",
                "choices": ["quiet", "performance"],
                "profile": "quiet",
                "transport": "embedded-controller",
                "status": "available",
            },
        ],
        "legacy_aggregate": {"present": True, "enabled": True},
        "observation_status": "complete",
    }


class BdfsPlatformProfileViewTests(unittest.TestCase):
    def test_preserves_independent_provider_choices_and_provenance(self) -> None:
        view = MODULE.build_view(fixture())
        self.assertEqual(len(view["providers"]), 2)
        self.assertEqual(view["providers"][0]["choices"], ["low-power", "balanced"])
        self.assertEqual(view["providers"][1]["choices"], ["quiet", "performance"])
        self.assertEqual(view["kernel_provenance"]["source_revision"],
                         "0123456789abcdef0123456789abcdef01234567")

    def test_view_is_explicitly_read_only(self) -> None:
        view = MODULE.build_view(fixture())
        self.assertEqual(view["control_mode"], "read-only")
        self.assertFalse(view["profile_writes_supported"])

    def test_profile_outside_provider_choices_becomes_indeterminate(self) -> None:
        source = fixture()
        source["providers"][0]["profile"] = "turbo"
        view = MODULE.build_view(source)
        self.assertEqual(view["providers"][0]["status"], "indeterminate")
        self.assertFalse(view["providers"][0]["profile_matches_choices"])

    def test_missing_current_profile_is_indeterminate(self) -> None:
        source = fixture()
        source["providers"][0]["profile"] = None
        view = MODULE.build_view(source)
        self.assertEqual(view["providers"][0]["status"], "indeterminate")
        self.assertFalse(view["providers"][0]["profile_matches_choices"])

    def test_duplicate_provider_is_rejected(self) -> None:
        source = fixture()
        source["providers"].append(dict(source["providers"][0]))
        with self.assertRaises(ValueError):
            MODULE.build_view(source)

    def test_noncanonical_provider_path_is_rejected(self) -> None:
        source = fixture()
        source["providers"][0]["sysfs_path"] = "/sys/firmware/acpi/platform_profile"
        with self.assertRaises(ValueError):
            MODULE.build_view(source)

    def test_incomplete_kernel_provenance_is_rejected(self) -> None:
        source = fixture()
        source["kernel"]["artifact_sha256"] = "unknown"
        with self.assertRaises(ValueError):
            MODULE.build_view(source)

    def test_malformed_status_type_is_rejected_cleanly(self) -> None:
        source = fixture()
        source["observation_status"] = []
        with self.assertRaises(ValueError):
            MODULE.build_view(source)


if __name__ == "__main__":
    unittest.main()
