"""Offline tests for the BDFS LinuxBoot support matrix contract."""
import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas/bdfs/linuxboot-support-matrix.schema.json").read_text())
FIXTURE = json.loads((ROOT / "profiles/boot/linuxboot-support-matrix.example.json").read_text())

import importlib.util
SPEC = importlib.util.spec_from_file_location(
    "validate_linuxboot_support_matrix",
    ROOT / "scripts/validate-linuxboot-support-matrix.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class LinuxBootSupportMatrixTests(unittest.TestCase):
    def test_draft_fixture_matches_schema_and_semantic_contract(self):
        self.assertEqual(Draft202012Validator(SCHEMA).validate(FIXTURE), None)
        self.assertEqual(MODULE.validate(FIXTURE, SCHEMA), [])
        self.assertEqual(FIXTURE["activation_state"], "draft")
        self.assertTrue(all(row["status"] == "planned" for row in FIXTURE["platform_matrix"]))

    def test_placeholder_firmware_identity_cannot_be_activated(self):
        promoted = copy.deepcopy(FIXTURE)
        promoted["activation_state"] = "verified"
        errors = MODULE.validate(promoted, SCHEMA)
        self.assertTrue(any("placeholder immutable firmware source revision" in e for e in errors))
        self.assertTrue(any("non-placeholder firmware SHA-256" in e for e in errors))
        self.assertTrue(any("emulator/hardware-tested" in e for e in errors))
        self.assertTrue(any("verified BDFS production-kernel manifest" in e for e in errors))
        self.assertTrue(any("production-kernel manifest revision" in e for e in errors))
        self.assertTrue(any("firmware provenance URI" in e for e in errors))

    def test_hardware_test_claim_requires_explicit_board_evidence(self):
        candidate = copy.deepcopy(FIXTURE)
        row = candidate["platform_matrix"][0]
        row["status"] = "hardware-tested"
        row["evidence"] = ["ci:run-123"]
        errors = MODULE.validate(candidate, SCHEMA)
        self.assertTrue(any("requires board:/hardware: evidence" in e for e in errors))

    def test_tested_states_require_evidence(self):
        candidate = copy.deepcopy(FIXTURE)
        candidate["platform_matrix"][0]["status"] = "emulator-tested"
        errors = MODULE.validate(candidate, SCHEMA)
        self.assertTrue(any("emulator-tested requires evidence" in e for e in errors))

    def test_linuxboot_handoff_must_match_platform_firmware(self):
        candidate = copy.deepcopy(FIXTURE)
        candidate["platform_matrix"][0]["firmware"] = "coreboot"
        errors = MODULE.validate(candidate, SCHEMA)
        self.assertTrue(any("linuxboot-uefi-dxe requires uefi firmware" in e for e in errors))

    def test_selected_linuxboot_artifact_target_must_be_represented(self):
        candidate = copy.deepcopy(FIXTURE)
        candidate["firmware_artifact"]["target"] = "coreboot-payload"
        candidate["platform_matrix"][1]["firmware"] = "uefi"
        candidate["platform_matrix"][1]["handoff"] = "grub-uefi"
        errors = MODULE.validate(candidate, SCHEMA)
        self.assertTrue(any("firmware artifact target must be represented" in e for e in errors))

    def test_provenance_uri_must_be_absolute_https(self):
        candidate = copy.deepcopy(FIXTURE)
        candidate["firmware_artifact"]["provenance_uri"] = "not a uri"
        errors = MODULE.validate(candidate, SCHEMA)
        self.assertTrue(any("must be an absolute HTTPS URI" in e for e in errors))

    def test_firmware_mutation_and_permission_bypass_are_forbidden_by_schema(self):
        candidate = copy.deepcopy(FIXTURE)
        candidate["safety"]["firmware_mutation"] = True
        self.assertTrue(list(Draft202012Validator(SCHEMA).iter_errors(candidate)))


if __name__ == "__main__":
    unittest.main()
