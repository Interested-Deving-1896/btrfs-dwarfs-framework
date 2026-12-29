# SPDX-License-Identifier: GPL-2.0-or-later
"""Contract tests for immutable Linux imaging artifact records."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas/bdfs/linux-imaging-artifact.schema.json"


def reference_artifact() -> dict:
    """Return a synthetic artifact record, not a real image or qualification claim."""
    return {
        "schema_version": "1.0.0",
        "artifact_id": "fixture-live-image-001",
        "kind": "iso",
        "path": "/fixtures/example-linux.iso",
        "size_bytes": 4096,
        "sha256": "a" * 64,
        "read_only": True,
        "source": {
            "project": "penguins-eggs-suite",
            "generation": "unknown",
            "revision": "unknown",
        },
        "validation": {"state": "not-run", "evidence": []},
    }


class LinuxImagingArtifactSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(
            schema, format_checker=FormatChecker()
        )

    def errors(self, artifact: dict) -> list:
        return list(self.validator.iter_errors(artifact))

    def test_synthetic_artifact_record_is_valid(self) -> None:
        self.assertEqual(self.errors(reference_artifact()), [])

    def test_malformed_sha256_is_rejected(self) -> None:
        artifact = reference_artifact()
        artifact["sha256"] = "not-a-digest"
        self.assertTrue(self.errors(artifact))

    def test_mutable_artifact_record_is_rejected(self) -> None:
        artifact = reference_artifact()
        artifact["read_only"] = False
        self.assertTrue(self.errors(artifact))

    def test_relative_artifact_path_is_rejected(self) -> None:
        artifact = reference_artifact()
        artifact["path"] = "../example.iso"
        self.assertTrue(self.errors(artifact))

    def test_unknown_generation_is_explicitly_allowed(self) -> None:
        artifact = reference_artifact()
        artifact["source"]["generation"] = "unknown"
        self.assertEqual(self.errors(artifact), [])

    def test_unknown_properties_are_rejected(self) -> None:
        artifact = reference_artifact()
        artifact["authorization"] = {"mutations_authorized": True}
        self.assertTrue(self.errors(artifact))


if __name__ == "__main__":
    unittest.main()
