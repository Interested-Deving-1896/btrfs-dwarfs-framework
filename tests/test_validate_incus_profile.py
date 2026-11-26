#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests for the BDFS Incus profile contract validator."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.validate_incus_profile import load_profile_text, validate_profile


VALID = {
    "name": "bdfs-privileged",
    "description": "BDFS privileged integration runner",
    "config": {
        "security.privileged": "true",
        "security.nesting": "true",
        "linux.kernel_modules": "btrfs,fuse,loop,overlay",
        "limits.cpu": "4",
        "limits.memory": "8GB",
        "cloud-init.vendor-data": (
            "#cloud-config\npackages:\n"
            "  - btrfs-progs\n  - fuse3\n  - fuse-overlayfs\n"
        ),
    },
    "devices": {
        "root": {"type": "disk", "path": "/", "pool": "default", "size": "40GB"},
        "dev": {"type": "disk", "source": "/dev", "path": "/dev"},
        "fuse": {"type": "unix-char", "source": "/dev/fuse", "path": "/dev/fuse"},
        "eth0": {"type": "nic", "nictype": "bridged", "parent": "runner", "name": "eth0"},
    },
}


class IncusProfileValidatorTests(unittest.TestCase):
    def test_valid_profile(self):
        self.assertEqual(validate_profile(VALID), [])

    def test_requires_privileged_mode(self):
        profile = {**VALID, "config": {**VALID["config"], "security.privileged": "false"}}
        self.assertTrue(any("security.privileged" in e for e in validate_profile(profile)))

    def test_requires_fuse_device(self):
        profile = {**VALID, "devices": {**VALID["devices"], "fuse": {}}}
        self.assertTrue(any("devices.fuse" in e for e in validate_profile(profile)))

    def test_rejects_duplicate_yaml_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate YAML key"):
            load_profile_text("name: one\nname: two\n")

    def test_rejects_non_mapping_document(self):
        with self.assertRaisesRegex(ValueError, "YAML mapping"):
            load_profile_text("- not-a-profile\n")


if __name__ == "__main__":
    unittest.main()
