# SPDX-License-Identifier: GPL-2.0-or-later
"""Synthetic end-to-end Suite-to-BDFS artifact handoff contract test.

The test exercises only temporary files and pinned-contract fixture metadata.
It does not import Suite, load a generation backend, access a host artifact,
or create a BDFS workspace/snapshot.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from linux_imaging_artifact_verify import verify_artifact_record
from linux_imaging_stage import stage_artifact


class LinuxImagingHandoffTests(unittest.TestCase):
    def test_suite_provenance_record_survives_bdfs_stage_and_byte_verification(self) -> None:
        payload = b"synthetic-suite-artifact\x00fixture\n"
        digest = hashlib.sha256(payload).hexdigest()

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "suite-output.iso"
            destination_dir = root / "bdfs-staging"
            destination_dir.mkdir()
            destination = destination_dir / "suite-output.iso"
            source.write_bytes(payload)

            staged = stage_artifact(
                str(source),
                str(destination),
                digest,
                len(payload),
                apply=True,
            )
            self.assertEqual("staged", staged["result"])
            self.assertTrue(staged["destination_verified"])
            self.assertTrue(staged["source_preserved"])
            self.assertTrue(staged["writes_performed"])
            self.assertEqual(payload, source.read_bytes())

            # These are fixture pins, not claims about a live Suite/backend run.
            record = {
                "schema_version": "1.0.0",
                "artifact_id": "suite-fixture-001",
                "kind": "iso",
                "path": str(destination),
                "size_bytes": len(payload),
                "sha256": digest,
                "read_only": True,
                "source": {
                    "project": "penguins-eggs-suite",
                    "generation": "next",
                    "revision": "c" * 40,
                    "backend_id": "next",
                    "backend_revision": "665afd89b7d77f2c8033654a0ff2a54ddf9005a0",
                },
                "validation": {"state": "not-run", "evidence": []},
            }
            schema_path = ROOT / "schemas/bdfs/linux-imaging-artifact.schema.json"
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            errors = list(Draft202012Validator(
                schema, format_checker=FormatChecker()
            ).iter_errors(record))
            self.assertEqual([], errors)

            verified = verify_artifact_record(record, schema)
            self.assertEqual("verified", verified["result"])
            self.assertEqual(digest, verified["sha256"])
            self.assertEqual(len(payload), verified["size_bytes"])
            self.assertTrue(verified["read_only"])
            self.assertFalse(verified["writes_performed"])
            self.assertEqual(payload, source.read_bytes())

    def test_tampered_staged_bytes_fail_independent_record_verification(self) -> None:
        payload = b"original fixture bytes"
        digest = hashlib.sha256(payload).hexdigest()
        with tempfile.TemporaryDirectory() as temporary:
            artifact = Path(temporary) / "artifact.iso"
            artifact.write_bytes(payload)
            record = {
                "schema_version": "1.0.0",
                "artifact_id": "suite-fixture-002",
                "kind": "iso",
                "path": str(artifact),
                "size_bytes": len(payload),
                "sha256": digest,
                "read_only": True,
                "source": {
                    "project": "penguins-eggs-suite",
                    "generation": "next",
                    "revision": "c" * 40,
                    "backend_id": "next",
                    "backend_revision": "665afd89b7d77f2c8033654a0ff2a54ddf9005a0",
                },
                "validation": {"state": "not-run", "evidence": []},
            }
            artifact.write_bytes(b"tampered fixture bytes")
            schema = json.loads(
                (ROOT / "schemas/bdfs/linux-imaging-artifact.schema.json").read_text(encoding="utf-8")
            )
            with self.assertRaisesRegex(ValueError, "size mismatch|SHA-256 mismatch"):
                verify_artifact_record(record, schema)


if __name__ == "__main__":
    unittest.main()
