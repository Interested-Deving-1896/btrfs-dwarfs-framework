# SPDX-License-Identifier: GPL-2.0-or-later
"""Regression tests for the BDFS-owned xnulinux capability schema."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas/xnulinux-platform-capability.schema.json"
VALIDATOR_SCRIPT = ROOT / "scripts/bdfs-validate-manifests.py"
SPEC = importlib.util.spec_from_file_location("bdfs_validate_manifests", VALIDATOR_SCRIPT)
assert SPEC and SPEC.loader
VALIDATOR_MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR_MODULE)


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
            "source_revision": "0123456789abcdef0123456789abcdef01234567",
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
            schema, format_checker=FormatChecker()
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
        with tempfile.TemporaryDirectory() as directory:
            document = Path(directory) / "profile.json"
            document.write_text(json.dumps(profile), encoding="utf-8")
            failures = VALIDATOR_MODULE.validate_document(document, "xnulinux")
        self.assertTrue(any("invalid RFC 3339 date-time" in failure for failure in failures))


if __name__ == "__main__":
    unittest.main()
