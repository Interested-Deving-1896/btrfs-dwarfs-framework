# SPDX-License-Identifier: GPL-2.0-or-later
"""Contract tests for the offline-first Linux Imaging Engine job schema."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas/bdfs/linux-imaging-job.schema.json"


def reference_job() -> dict:
    """Return synthetic plan data; it does not describe a real image or backend."""
    return {
        "schema_version": "1.0.0",
        "job_id": "fixture-linux-image-001",
        "operation": "inspect",
        "execution_mode": "plan-only",
        "source": {
            "kind": "iso",
            "path": "/fixtures/example-linux.iso",
            "generation": "unknown",
        },
        "backend": {"selection": "unselected"},
        "authorization": {"mutations_authorized": False},
    }


class LinuxImagingJobSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        cls.validator = Draft202012Validator(
            schema, format_checker=FormatChecker()
        )

    def errors(self, job: dict) -> list:
        return list(self.validator.iter_errors(job))

    def test_synthetic_plan_only_job_is_valid(self) -> None:
        self.assertEqual(self.errors(reference_job()), [])

    def test_execution_mode_cannot_be_enabled(self) -> None:
        job = reference_job()
        job["execution_mode"] = "execute"
        self.assertTrue(self.errors(job))

    def test_mutation_authorization_must_remain_false(self) -> None:
        job = reference_job()
        job["authorization"]["mutations_authorized"] = True
        self.assertTrue(self.errors(job))

    def test_relative_source_path_is_rejected(self) -> None:
        job = reference_job()
        job["source"]["path"] = "../example.iso"
        self.assertTrue(self.errors(job))

    def test_pinned_backend_requires_immutable_revision(self) -> None:
        job = reference_job()
        job["backend"] = {
            "selection": "pinned",
            "backend_id": "penguins-eggs",
        }
        self.assertTrue(self.errors(job))

    def test_mutating_operation_requires_explicit_destination(self) -> None:
        job = reference_job()
        job["operation"] = "export"
        self.assertTrue(self.errors(job))

    def test_unknown_properties_are_rejected(self) -> None:
        job = reference_job()
        job["shell_command"] = "mkisofs ..."
        self.assertTrue(self.errors(job))


if __name__ == "__main__":
    unittest.main()
