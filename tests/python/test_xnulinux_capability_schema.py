# SPDX-License-Identifier: GPL-2.0-or-later
"""Regression tests for the BDFS-owned xnulinux capability schema."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas/xnulinux-platform-capability.schema.json"


def reference_profile() -> dict:
    """Return synthetic contract data; this is not a claim of hardware support."""
    return {
        "schema_version": "1.0.0",
        "profile_id": "test-only-arm64-candidate",
        "host": {
            "os": "synthetic-linux",
            "kernel_release": "test-kernel",
            "kernel_headers": "test-headers",
            "page_size_bytes": 4096,
        },
        "cpu": {
            "architecture": "aarch64",
            "endianness": "little",
            "features": ["FEAT_PAuth"],
        },
        "memory": {
            "total_bytes": 17179869184,
            "xnu_reserved_bytes": 8589934592,
        },
        "xnulinux": {
            "source_revision": "0123456789abcdef",
            "required_cpu_features": ["FEAT_PAuth"],
            "required_page_size_bytes": 4096,
        },
        "qualification": {
            "state": "candidate",
            "observed_at": "2026-01-01T00:00:00Z",
            "evidence": [],
        },
    }


class XnuLinuxCapabilitySchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.validator = Draft202012Validator(
            schema, format_checker=Draft202012Validator.FORMAT_CHECKER
        )

    def test_synthetic_candidate_profile_is_valid(self) -> None:
        self.assertEqual(list(self.validator.iter_errors(reference_profile())), [])

    def test_missing_cpu_architecture_is_rejected(self) -> None:
        profile = reference_profile()
        del profile["cpu"]["architecture"]
        self.assertTrue(list(self.validator.iter_errors(profile)))

    def test_unknown_qualification_state_is_rejected(self) -> None:
        profile = reference_profile()
        profile["qualification"]["state"] = "works-on-my-machine"
        self.assertTrue(list(self.validator.iter_errors(profile)))

    def test_malformed_observation_timestamp_is_rejected(self) -> None:
        profile = reference_profile()
        profile["qualification"]["observed_at"] = "not-a-timestamp"
        self.assertTrue(list(self.validator.iter_errors(profile)))


if __name__ == "__main__":
    unittest.main()
