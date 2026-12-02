# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests for BDFS read-only xnulinux host inventory."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/bdfs-xnulinux-inventory.py"
SCHEMA = ROOT / "schemas/xnulinux-platform-capability.schema.json"
SPEC = importlib.util.spec_from_file_location("bdfs_xnulinux_inventory", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class BdfsXnuLinuxInventoryTests(unittest.TestCase):
    def test_inventory_emits_schema_valid_candidate(self) -> None:
        schema = __import__("json").loads(SCHEMA.read_text(encoding="utf-8"))
        profile = MODULE.build_profile("0123456789abcdef0123456789abcdef01234567")
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        self.assertEqual(list(validator.iter_errors(profile)), [])
        self.assertEqual(profile["qualification"]["state"], "candidate")

    def test_detected_devices_never_claim_tested_status(self) -> None:
        profile = MODULE.build_profile("0123456789abcdef0123456789abcdef01234567")
        for group in profile.get("devices", {}).values():
            for device in group:
                self.assertEqual(device["status"], "detected")

    def test_short_or_non_hex_source_revision_is_rejected(self) -> None:
        for revision in ("not-a-commit", "0123456789abcdef"):
            with self.subTest(revision=revision), self.assertRaises(SystemExit):
                MODULE.source_revision(revision)


if __name__ == "__main__":
    unittest.main()
