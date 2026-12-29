# SPDX-License-Identifier: GPL-2.0-or-later
"""Fixture-backed tests for read-only Linux Imaging Engine artifact verification."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from linux_imaging_artifact_verify import ArtifactVerificationError, verify_artifact_record


class LinuxImagingArtifactVerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = json.loads(
            (ROOT / "schemas/bdfs/linux-imaging-artifact.schema.json").read_text(encoding="utf-8")
        )

    def make_record(self, path: Path, data: bytes) -> dict:
        return {
            "schema_version": "1.0.0",
            "artifact_id": "fixture-image-001",
            "kind": "iso",
            "path": str(path),
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "read_only": True,
            "source": {
                "project": "penguins-eggs-suite",
                "generation": "next",
                "revision": "a" * 40,
                "backend_id": "next",
                "backend_revision": "b" * 40,
            },
            "validation": {"state": "not-run", "evidence": []},
        }

    def test_matching_file_is_verified_without_writes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.iso"
            data = b"synthetic-image-fixture\x00\x01"
            path.write_bytes(data)
            result = verify_artifact_record(self.make_record(path, data), self.schema)
            self.assertEqual(
                {"result", "artifact_id", "path", "size_bytes", "sha256",
                 "read_only", "writes_performed"},
                set(result),
            )
            self.assertEqual("verified", result["result"])
            self.assertEqual("fixture-image-001", result["artifact_id"])
            self.assertEqual(str(path), result["path"])
            self.assertEqual(len(data), result["size_bytes"])
            self.assertEqual(hashlib.sha256(data).hexdigest(), result["sha256"])
            self.assertIs(result["read_only"], True)
            self.assertIs(result["writes_performed"], False)
            self.assertEqual(data, path.read_bytes())

    def test_size_mismatch_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.iso"
            data = b"fixture"
            path.write_bytes(data)
            record = self.make_record(path, data)
            record["size_bytes"] += 1
            with self.assertRaisesRegex(ArtifactVerificationError, "size mismatch"):
                verify_artifact_record(record, self.schema)

    def test_digest_mismatch_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.iso"
            data = b"fixture"
            path.write_bytes(data)
            record = self.make_record(path, data)
            record["sha256"] = "0" * 64
            with self.assertRaisesRegex(ArtifactVerificationError, "SHA-256 mismatch"):
                verify_artifact_record(record, self.schema)

    def test_symlink_path_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target.iso"
            link = Path(directory) / "linked.iso"
            data = b"fixture"
            target.write_bytes(data)
            link.symlink_to(target)
            record = self.make_record(link, data)
            with self.assertRaisesRegex(ArtifactVerificationError, "symlinks"):
                verify_artifact_record(record, self.schema)

    def test_symlink_parent_directory_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real_parent = root / "real"
            real_parent.mkdir()
            artifact = real_parent / "fixture.iso"
            data = b"fixture"
            artifact.write_bytes(data)
            alias = root / "alias"
            alias.symlink_to(real_parent, target_is_directory=True)
            record = self.make_record(alias / "fixture.iso", data)
            with self.assertRaisesRegex(ArtifactVerificationError, "symlinks"):
                verify_artifact_record(record, self.schema)

    def test_non_normalized_path_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "fixture.iso"
            data = b"fixture"
            artifact.write_bytes(data)
            record = self.make_record(artifact, data)
            record["path"] = f"{root}/./fixture.iso"
            with self.assertRaisesRegex(ArtifactVerificationError, "normalized"):
                verify_artifact_record(record, self.schema)

    def test_non_regular_file_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            record = self.make_record(path, b"")
            with self.assertRaises(ArtifactVerificationError):
                verify_artifact_record(record, self.schema)

    def test_fifo_path_is_rejected_without_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.fifo"
            import os
            os.mkfifo(path)
            record = self.make_record(path, b"")
            with self.assertRaises(ArtifactVerificationError):
                verify_artifact_record(record, self.schema)

    def test_cli_verifies_record_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "fixture.iso"
            data = b"cli-image-fixture"
            artifact.write_bytes(data)
            record_path = root / "record.json"
            record_path.write_text(json.dumps(self.make_record(artifact, data)), encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable, str(ROOT / "scripts/linux_imaging_artifact_verify.py"),
                    "--record", str(record_path),
                ],
                check=False, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(0, completed.returncode, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual("verified", result["result"])
            self.assertEqual("fixture-image-001", result["artifact_id"])
            self.assertEqual(str(artifact), result["path"])
            self.assertEqual(len(data), result["size_bytes"])
            self.assertEqual(hashlib.sha256(data).hexdigest(), result["sha256"])
            self.assertIs(result["read_only"], True)
            self.assertIs(result["writes_performed"], False)


if __name__ == "__main__":
    unittest.main()
