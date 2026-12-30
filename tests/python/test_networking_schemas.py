# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline contract tests for the BDFS Agnostic Network & Networking Engine."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "schemas" / "bdfs"


def valid_provider() -> dict:
    """Synthetic provider declaration; it does not imply runtime support."""
    return {
        "schema_version": "1.0.0",
        "provider_id": "bdfs.test.network-inventory",
        "name": "Synthetic network inventory provider",
        "domain": "inventory",
        "provider_version": "0.0.0-test",
        "source": {
            "repository": "https://example.invalid/bdfs-test-provider",
            "revision": "0123456789abcdef",
            "license_review": "not-reviewed",
        },
        "capabilities": ["interface.inventory", "route.inventory"],
        "operation_classes": ["observe", "diagnose"],
        "safety": {
            "enabled_by_default": False,
            "requires_explicit_enablement": True,
            "requires_operator_approval": True,
            "network_listener": "none",
            "secrets_mode": "none",
        },
    }


def valid_observation() -> dict:
    """Synthetic evidence; it is not collected from a real host."""
    return {
        "schema_version": "1.0.0",
        "observation_id": "fixture-link-001",
        "observed_at": "2026-12-29T12:00:00Z",
        "provider_id": "bdfs.test.network-inventory",
        "kind": "interface",
        "state": "detected",
        "confidence": "high",
        "data": {"name": "fixture0", "ifindex": 7, "mtu": 1500, "up": False},
        "provenance": {
            "provider_version": "0.0.0-test",
            "source_revision": "0123456789abcdef",
            "method": "synthetic-fixture",
        },
    }


class NetworkContractSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.provider_validator = Draft202012Validator(
            json.loads((SCHEMAS / "network-provider.schema.json").read_text()),
            format_checker=FormatChecker(),
        )
        cls.observation_validator = Draft202012Validator(
            json.loads((SCHEMAS / "network-observation.schema.json").read_text()),
            format_checker=FormatChecker(),
        )

    def test_synthetic_read_only_provider_is_valid(self) -> None:
        self.assertEqual(list(self.provider_validator.iter_errors(valid_provider())), [])

    def test_provider_cannot_be_enabled_by_default(self) -> None:
        provider = valid_provider()
        provider["safety"]["enabled_by_default"] = True
        self.assertTrue(list(self.provider_validator.iter_errors(provider)))

    def test_provider_requires_explicit_enablement(self) -> None:
        provider = valid_provider()
        provider["safety"]["requires_explicit_enablement"] = False
        self.assertTrue(list(self.provider_validator.iter_errors(provider)))

    def test_mutating_provider_requires_operator_approval(self) -> None:
        provider = valid_provider()
        provider["operation_classes"].append("mutate")
        provider["safety"]["requires_operator_approval"] = False
        self.assertTrue(list(self.provider_validator.iter_errors(provider)))

    def test_sensing_provider_requires_consent(self) -> None:
        provider = valid_provider()
        provider["domain"] = "wireless-sensing"
        provider["operation_classes"].append("collect-sensing-data")
        provider["safety"]["sensing_consent_required"] = False
        self.assertTrue(list(self.provider_validator.iter_errors(provider)))

    def test_unknown_operation_class_is_rejected(self) -> None:
        provider = valid_provider()
        provider["operation_classes"].append("execute-arbitrary-command")
        self.assertTrue(list(self.provider_validator.iter_errors(provider)))

    def test_synthetic_observation_is_valid(self) -> None:
        self.assertEqual(list(self.observation_validator.iter_errors(valid_observation())), [])

    def test_malformed_timestamp_is_rejected(self) -> None:
        observation = valid_observation()
        observation["observed_at"] = "yesterday"
        self.assertTrue(list(self.observation_validator.iter_errors(observation)))

    def test_credentials_are_not_allowed_as_top_level_fields(self) -> None:
        observation = valid_observation()
        observation["password"] = "must-not-be-recorded"
        self.assertTrue(list(self.observation_validator.iter_errors(observation)))

    def test_secret_like_data_keys_are_rejected(self) -> None:
        observation = valid_observation()
        observation["data"]["wifi_password"] = "must-not-be-recorded"
        self.assertTrue(list(self.observation_validator.iter_errors(observation)))

    def test_detected_does_not_claim_connected(self) -> None:
        observation = valid_observation()
        self.assertEqual(observation["state"], "detected")
        self.assertNotEqual(observation["state"], "connected")


if __name__ == "__main__":
    unittest.main()
