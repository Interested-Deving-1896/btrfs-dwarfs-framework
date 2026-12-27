# SPDX-License-Identifier: GPL-2.0-or-later
"""Synthetic fixture tests for copy-preserving Linux Imaging artifact staging."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from linux_imaging_stage import StagingError, stage_artifact


class LinuxImagingStagingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source.iso"
        self.destination = self.root / "staged.iso"
        self.data = b"synthetic-suite-to-bdfs-image-fixture\x00\x01"
        self.source.write_bytes(self.data)
        self.digest = hashlib.sha256(self.data).hexdigest()

    def stage(self, **kwargs):
        return stage_artifact(
            str(self.source), str(self.destination), self.digest, len(self.data), **kwargs
        )

    def test_default_is_dry_run_and_preserves_source(self) -> None:
        result = self.stage()
        self.assertEqual("ready", result["result"])
        self.assertFalse(result["writes_performed"])
        self.assertFalse(self.destination.exists())
        self.assertEqual(self.data, self.source.read_bytes())

    def test_confirmed_copy_is_verified_and_source_is_preserved(self) -> None:
        result = self.stage(apply=True)
        self.assertEqual("staged", result["result"])
        self.assertTrue(result["writes_performed"])
        self.assertTrue(result["destination_verified"])
        self.assertEqual(self.data, self.destination.read_bytes())
        self.assertEqual(self.data, self.source.read_bytes())

    def test_existing_destination_is_never_overwritten(self) -> None:
        self.destination.write_bytes(b"keep-me")
        with self.assertRaisesRegex(StagingError, "already exists"):
            self.stage(apply=True)
        self.assertEqual(b"keep-me", self.destination.read_bytes())

    def test_digest_mismatch_is_rejected_before_copy(self) -> None:
        with self.assertRaisesRegex(StagingError, "SHA-256"):
            stage_artifact(
                str(self.source), str(self.destination), "0" * 64, len(self.data), apply=True
            )
        self.assertFalse(self.destination.exists())

    def test_size_mismatch_is_rejected_before_copy(self) -> None:
        with self.assertRaisesRegex(StagingError, "size"):
            stage_artifact(
                str(self.source), str(self.destination), self.digest, len(self.data) + 1,
                apply=True,
            )
        self.assertFalse(self.destination.exists())

    def test_source_symlink_is_rejected(self) -> None:
        link = self.root / "source-link.iso"
        link.symlink_to(self.source)
        with self.assertRaises(StagingError):
            stage_artifact(str(link), str(self.destination), self.digest, len(self.data))

    def test_symlinked_parent_is_rejected(self) -> None:
        real = self.root / "real"
        real.mkdir()
        alias = self.root / "alias"
        alias.symlink_to(real, target_is_directory=True)
        with self.assertRaises(StagingError):
            stage_artifact(
                str(self.source), str(alias / "staged.iso"), self.digest, len(self.data),
                apply=True,
            )

    def test_non_normalized_path_is_rejected(self) -> None:
        with self.assertRaisesRegex(StagingError, "normalized"):
            stage_artifact(
                str(self.root / "." / "source.iso"), str(self.destination),
                self.digest, len(self.data),
            )

    def test_same_source_and_destination_is_rejected(self) -> None:
        with self.assertRaisesRegex(StagingError, "different"):
            stage_artifact(
                str(self.source), str(self.source), self.digest, len(self.data), apply=True
            )

    def test_fifo_source_is_rejected_without_blocking(self) -> None:
        fifo = self.root / "source.fifo"
        os.mkfifo(fifo)
        with self.assertRaises(StagingError):
            stage_artifact(str(fifo), str(self.destination), self.digest, len(self.data))

    def test_cli_without_confirmation_is_dry_run(self) -> None:
        completed = subprocess.run(
            [
                sys.executable, str(ROOT / "scripts/linux_imaging_stage.py"),
                "--source", str(self.source), "--destination", str(self.destination),
                "--sha256", self.digest, "--size-bytes", str(len(self.data)),
            ],
            check=False, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual("ready", json.loads(completed.stdout)["result"])
        self.assertFalse(self.destination.exists())

    def test_cli_confirmation_creates_verified_copy(self) -> None:
        completed = subprocess.run(
            [
                sys.executable, str(ROOT / "scripts/linux_imaging_stage.py"),
                "--source", str(self.source), "--destination", str(self.destination),
                "--sha256", self.digest, "--size-bytes", str(len(self.data)),
                "--confirm-copy",
            ],
            check=False, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertTrue(json.loads(completed.stdout)["destination_verified"])
        self.assertEqual(self.data, self.source.read_bytes())
        self.assertEqual(self.data, self.destination.read_bytes())


if __name__ == "__main__":
    unittest.main()
