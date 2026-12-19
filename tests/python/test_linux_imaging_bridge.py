# SPDX-License-Identifier: GPL-2.0-or-later
"""Fixture-backed tests for the BDFS ↔ Penguins-Eggs-Suite metadata bridge."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from linux_imaging_plan import PlanError, build_plan


def fixture_job() -> dict:
    return {
        "schema_version": "1.0.0",
        "job_id": "fixture-linux-image-002",
        "operation": "inspect",
        "execution_mode": "plan-only",
        "source": {
            "kind": "iso",
            "path": "/fixtures/example.iso",
            "generation": "next",
        },
        "backend": {
            "selection": "pinned",
            "backend_id": "next",
            "revision": "a" * 40,
            "requested_capabilities": ["inspect"],
        },
        "authorization": {"mutations_authorized": False},
    }


def fixture_description() -> dict:
    return {
        "contract_version": "1.0.0",
        "backend_id": "next",
        "generation": "next",
        "display_name": "Next generation",
        "source_repository": "Interested-Deving-1896/oa-tools",
        "source_revision": "a" * 40,
        "adapter_mode": "metadata-only",
        "execution_available": False,
    }


def fixture_capabilities() -> dict:
    return {
        "backend_id": "next",
        "source_repository": "Interested-Deving-1896/oa-tools",
        "source_revision": "a" * 40,
        "inventory_status": "unverified",
        "capabilities": [],
        "adapter_mode": "metadata-only",
        "execution_available": False,
    }


class LinuxImagingBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = json.loads(
            (ROOT / "schemas/bdfs/linux-imaging-job.schema.json").read_text(encoding="utf-8")
        )

    def test_matching_suite_snapshot_produces_blocked_non_executable_plan(self) -> None:
        result = build_plan(fixture_job(), fixture_description(), fixture_capabilities(), self.schema)
        self.assertEqual("blocked", result["result"])
        self.assertEqual("unverified", result["inventory_status"])
        self.assertFalse(result["execution_allowed"])
        self.assertFalse(result["mutations_authorized"])
        self.assertFalse(result["writes_performed"])

    def test_backend_revision_mismatch_is_rejected(self) -> None:
        description = fixture_description()
        description["source_revision"] = "b" * 40
        with self.assertRaises(PlanError):
            build_plan(fixture_job(), description, fixture_capabilities(), self.schema)

    def test_capability_identity_mismatch_is_rejected(self) -> None:
        capabilities = fixture_capabilities()
        capabilities["backend_id"] = "legacy"
        with self.assertRaises(PlanError):
            build_plan(fixture_job(), fixture_description(), capabilities, self.schema)

    def test_execution_enabled_by_suite_snapshot_is_rejected(self) -> None:
        capabilities = fixture_capabilities()
        capabilities["execution_available"] = True
        with self.assertRaises(PlanError):
            build_plan(fixture_job(), fixture_description(), capabilities, self.schema)

    def test_unselected_backend_is_rejected(self) -> None:
        job = fixture_job()
        job["backend"] = {"selection": "unselected"}
        with self.assertRaises(PlanError):
            build_plan(job, fixture_description(), fixture_capabilities(), self.schema)

    def test_cli_runs_against_fixture_files_without_backend_execution(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            paths = {}
            for name, value in (
                ("job", fixture_job()),
                ("description", fixture_description()),
                ("capabilities", fixture_capabilities()),
            ):
                path = Path(directory) / f"{name}.json"
                path.write_text(json.dumps(value), encoding="utf-8")
                paths[name] = str(path)
            completed = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/linux_imaging_plan.py"),
                    "--job", paths["job"],
                    "--suite-description", paths["description"],
                    "--suite-capabilities", paths["capabilities"],
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(0, completed.returncode, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual("blocked", result["result"])
            self.assertFalse(result["execution_allowed"])
            self.assertFalse(result["writes_performed"])


if __name__ == "__main__":
    unittest.main()
