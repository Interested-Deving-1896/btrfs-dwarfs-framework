import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from validate_integration_registry import validate_document


class IntegrationRegistryTests(unittest.TestCase):
    def fixture(self):
        sha = "a" * 40
        return {
            "schema_version": "1.0.0",
            "registry_id": "bdfs-integrations",
            "authority": {
                "repository": "Interested-Deving-1896/btrfs-dwarfs-framework",
                "mode": "read-only-inventory",
            },
            "entries": [{
                "id": "sample-upstream",
                "kind": "upstream-source",
                "ownership": {"registry": "bdfs", "adapter": "not-applicable"},
                "source": {"canonical_url": "https://github.com/example/project.git", "revision": sha},
                "checkout": {"path": "integrations/sample-upstream", "gitlink_sha": sha},
                "adapter_path": None,
                "license": {"status": "unverified", "spdx": None},
                "provenance": {"status": "incomplete", "evidence": []},
                "lifecycle": "inventory-only",
            }],
        }

    def test_valid_record_and_matching_gitlink(self):
        document = self.fixture()
        self.assertEqual(validate_document(document, {"integrations/sample-upstream": "a" * 40}), [])

    def test_rejects_mismatched_gitlink(self):
        document = self.fixture()
        errors = validate_document(document, {"integrations/sample-upstream": "b" * 40})
        self.assertTrue(any("gitlink SHA mismatch" in error for error in errors))

    def test_rejects_path_traversal(self):
        document = self.fixture()
        document["entries"][0]["checkout"]["path"] = "integrations/../../outside"
        errors = validate_document(document)
        self.assertTrue(any("safe integrations/" in error for error in errors))

    def test_rejects_unpinned_revision(self):
        document = self.fixture()
        document["entries"][0]["source"]["revision"] = "main"
        errors = validate_document(document)
        self.assertTrue(any("full 40-character commit SHA" in error for error in errors))

    def test_rejects_duplicate_ids(self):
        document = self.fixture()
        duplicate = dict(document["entries"][0])
        document["entries"].append(duplicate)
        errors = validate_document(document)
        self.assertTrue(any("duplicate integration id" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
