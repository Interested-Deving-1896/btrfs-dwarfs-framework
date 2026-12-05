# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests for the read-only BDFS declared-profile inventory adapter."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "bdfs-runtime-inventory.py"
SPEC = importlib.util.spec_from_file_location("bdfs_runtime_inventory", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class RuntimeInventoryTests(unittest.TestCase):
    def test_existing_profile_pair_is_reported_as_declared_not_live(self):
        report = MODULE.build_inventory(ROOT / "profiles", "fixture-revision-123")
        self.assertEqual(report["source_revision"], "fixture-revision-123")
        self.assertEqual(report["inventory_scope"], "repository_profiles_only")
        self.assertEqual(report["assessment_state"], "partial")
        self.assertEqual(report["coverage"]["live_host_probes"], 0)
        self.assertEqual(report["coverage"]["host_mutations"], 0)
        profile = next(item for item in report["profiles"]
                       if item["profile_id"] == "debian-12-amd64-minimal")
        self.assertEqual(profile["profile_state"], "declared")
        self.assertEqual(profile["target"]["architecture"], "amd64")
        self.assertEqual(profile["filesystem_capabilities"]["btrfs"], "unknown")
        self.assertEqual(profile["runtime_state"], "not_probed")

    def test_missing_filesystem_profile_is_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "profiles"
            (root / "distribution").mkdir(parents=True)
            source = ROOT / "profiles/distribution/debian-12-amd64-minimal.json"
            shutil.copyfile(source, root / "distribution" / source.name)
            report = MODULE.build_inventory(root, "fixture-revision-123")
            profile = report["profiles"][0]
            self.assertEqual(profile["profile_state"], "incomplete")
            self.assertIsNone(profile["target"])

    def test_invalid_profile_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "profiles"
            (root / "distribution").mkdir(parents=True)
            (root / "distribution" / "invalid.json").write_text(
                json.dumps({"profile_id": "invalid"}), encoding="utf-8"
            )
            with self.assertRaises(MODULE.InventoryError):
                MODULE.build_inventory(root, "fixture-revision-123")

    def test_profile_target_conflict_is_not_silently_reconciled(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "profiles"
            (root / "distribution").mkdir(parents=True)
            (root / "filesystem").mkdir(parents=True)
            dist = json.loads((ROOT / "profiles/distribution/debian-12-amd64-minimal.json").read_text())
            fs = json.loads((ROOT / "profiles/filesystem/debian-12-amd64-minimal.json").read_text())
            fs["target"]["architecture"] = "arm64"
            (root / "distribution" / "debian.json").write_text(json.dumps(dist), encoding="utf-8")
            (root / "filesystem" / "filesystem.json").write_text(json.dumps(fs), encoding="utf-8")
            report = MODULE.build_inventory(root, "fixture-revision-123")
            self.assertEqual(report["coverage"]["profile_conflicts"], 1)
            self.assertEqual(report["profiles"][0]["profile_state"], "conflict")
            self.assertIsNone(report["profiles"][0]["target"])


if __name__ == "__main__":
    unittest.main()
