# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline contract tests for the optional BDFS SDR integration."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INTEGRATION = ROOT / "integrations/agnostic-software-defined-radio-engine"


class AgnosticSdrContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.capabilities = json.loads(
            (INTEGRATION / "capabilities.json").read_text(encoding="utf-8")
        )
        cls.inventory = json.loads(
            (INTEGRATION / "source-inventory.json").read_text(encoding="utf-8")
        )
        cls.readme = (INTEGRATION / "README.md").read_text(encoding="utf-8")

    def test_engine_is_optional_and_not_production_qualified(self) -> None:
        self.assertFalse(self.capabilities["enabled_by_default"])
        self.assertEqual(self.capabilities["qualification"], "design_candidate")
        self.assertFalse(self.capabilities["production_activation"])
        self.assertEqual(self.capabilities["live_hardware_qualification"], "not_performed")

    def test_transmit_is_disabled_and_separately_gated(self) -> None:
        policy = self.capabilities["safety_policy"]
        self.assertTrue(policy["receive_only_default"])
        self.assertFalse(policy["transmit_enabled_by_default"])
        self.assertTrue(policy["transmit_requires_separate_explicit_authorization"])
        self.assertTrue(policy["no_automatic_device_firmware_flashing"])

    def test_inventory_contains_user_supplied_repository_candidates(self) -> None:
        names = {item["repository"] for item in self.inventory["user_owned_candidates"]}
        self.assertTrue({
            "Interested-Deving-1896/gqrx",
            "Interested-Deving-1896/MurPhySDR",
            "Interested-Deving-1896/SDR_baseband",
            "Interested-Deving-1896/maia-sdr",
            "Interested-Deving-1896/LimeSDR-USB",
            "Interested-Deving-1896/GNU-Radio-Projects",
        }.issubset(names))

    def test_no_source_is_claimed_as_admitted_or_qualified(self) -> None:
        self.assertEqual(
            self.inventory["status"],
            "research_inventory_not_admission_or_build_qualification",
        )
        for candidate in self.inventory["user_owned_candidates"]:
            self.assertNotEqual(candidate.get("source_status"), "admitted")
            self.assertNotEqual(candidate.get("qualification"), "qualified")

    def test_required_provenance_and_build_gates_are_present(self) -> None:
        gates = set(self.inventory["admission_gates"])
        self.assertIn("pin_exact_commit_or_release", gates)
        self.assertIn("inspect_all_license_and_notice_files", gates)
        self.assertIn("audit_submodules_and_downloaded_dependencies", gates)
        self.assertIn("build_in_unprivileged_disposable_workspace", gates)

    def test_sigmf_specification_and_software_implementations_are_distinguished(self) -> None:
        audit = self.inventory["resolved_candidate_observation"]["sigmf_software_implementations"]
        self.assertEqual(audit["sigmf_python"]["license_file"]["observed_terms"], "GNU Lesser General Public License version 3 text")
        self.assertEqual(audit["libsigmf"]["license_file"]["observed_terms"], "Apache License 2.0 text")
        self.assertEqual(len(audit["libsigmf"]["submodules"]), 2)
        submodule_terms = {item["repository"]: item["license_file"]["observed_terms"] for item in audit["libsigmf"]["submodules"]}
        self.assertEqual(submodule_terms["nlohmann/json"], "MIT License text")
        self.assertEqual(submodule_terms["google/flatbuffers"], "Apache License 2.0 text")
        self.assertIn("behind upstream by 16 commits", audit["libsigmf"]["upstream_comparison"]["comparison"])
        self.assertIn("not admitted", audit["sigmf_python"]["status"])
        self.assertIn("not admitted", audit["libsigmf"]["status"])
        self.assertIn("specification_and_documentation_only", audit["specification_repository"]["status"])

    def test_sensitive_capture_and_unsafe_radio_operations_are_explicitly_excluded(self) -> None:
        for behavior in (
            "jamming",
            "interference",
            "unauthorized interception",
            "unauthorized transmission",
            "evasion_of_spectrum_controls",
        ):
            self.assertIn(behavior, self.capabilities["safety_policy"]["prohibited_behaviors"])
        self.assertIn("Captured IQ may contain sensitive communications", self.readme)


if __name__ == "__main__":
    unittest.main()
