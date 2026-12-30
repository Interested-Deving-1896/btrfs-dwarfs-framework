# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline schema tests for metadata-only Penguins-eggs catalogue snapshots."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas/penguins-eggs-integrations-catalogue-snapshot.schema.json"


def snapshot() -> dict:
    return {
        "schema_version": "1.0.0",
        "catalogue": {
            "repository": "Interested-Deving-1896/penguins-eggs-integrations",
            "revision": "0123456789abcdef0123456789abcdef01234567",
        },
        "host": {"bdfs_version": "test-only", "os": "synthetic-linux", "architecture": "x86_64"},
        "entries": [{
            "id": "build-infra.btrfs-snapshot",
            "category": "build-infra",
            "path": "plugins/build-infra/btrfs-snapshot",
            "declared_capabilities": ["snapshot-metadata"],
            "requested_permissions": ["read-filesystem", "execute"],
            "compatibility": "unknown",
        }],
        "assessment": {
            "state": "unverified",
            "execution_policy": "metadata-only",
            "limitations": ["Synthetic fixture; no repository was fetched and no plugin code was loaded."],
        },
    }


class PenguinsEggsCatalogueSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.validator = Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))

    def assert_invalid(self, document: dict) -> None:
        self.assertTrue(list(self.validator.iter_errors(document)))

    def test_synthetic_metadata_snapshot_is_valid(self) -> None:
        self.assertEqual(list(self.validator.iter_errors(snapshot())), [])

    def test_catalogue_revision_must_be_immutable_commit(self) -> None:
        document = snapshot()
        document["catalogue"]["revision"] = "main"
        self.assert_invalid(document)

    def test_absolute_or_traversing_plugin_path_is_rejected(self) -> None:
        for path in ("/etc/passwd", "../outside", "plugins/../../outside", r"plugins\\escape"):
            with self.subTest(path=path):
                document = snapshot()
                document["entries"][0]["path"] = path
                self.assert_invalid(document)

    def test_execution_policy_cannot_be_promoted(self) -> None:
        document = snapshot()
        document["assessment"]["execution_policy"] = "execute"
        self.assert_invalid(document)

    def test_assessment_cannot_claim_verified_compatibility(self) -> None:
        document = snapshot()
        document["assessment"]["state"] = "verified"
        self.assert_invalid(document)

    def test_unknown_fields_are_rejected(self) -> None:
        document = snapshot()
        document["entries"][0]["shell_command"] = "run-me"
        self.assert_invalid(document)

    def test_permission_inventory_is_explicit(self) -> None:
        document = snapshot()
        document["entries"][0]["requested_permissions"] = ["root-everything"]
        self.assert_invalid(document)


if __name__ == "__main__":
    unittest.main()
