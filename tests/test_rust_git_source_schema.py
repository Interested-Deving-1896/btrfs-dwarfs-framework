import json
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
SCHEMA = ROOT / "Meta Mirror BDFS Blended Namespace/shared/rust-git-source.schema.json"

class RustGitSourceSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA.read_text(encoding="utf-8"))

    def test_schema_is_versioned_and_rejects_unknown_fields(self):
        self.assertEqual("fsa-rust-git-source-v1", self.schema["properties"]["format"]["const"])
        self.assertFalse(self.schema["additionalProperties"])

    def test_requires_full_chain_flush_and_rust_attestation(self):
        required = set(self.schema["required"])
        self.assertTrue({"full_pipeline_flush", "rust", "source_revision", "source_release_id"} <= required)
        flush = self.schema["properties"]["full_pipeline_flush"]
        self.assertEqual("live", flush["properties"]["execution_mode"]["const"])
        self.assertIn("repository", flush["required"])
        self.assertIn("run_attempt", flush["required"])
        self.assertIn("source_revision", flush["required"])
        self.assertEqual("success", flush["properties"]["conclusion"]["const"])
        self.assertIs(True, flush["properties"]["phase_inventory_complete"]["const"])
        phases = flush["properties"]["phase_results"]
        for name in ("source_phase", "content_phase", "readme_finish_phase", "enrichment_phase",
                     "source_mirror_phase", "mirror_phase", "gitlab_mirror_phase", "reconcile_phase",
                     "post_reconcile_phase", "publish_phase", "deploy_phase", "finalize"):
            self.assertEqual("success", phases["properties"][name]["const"])

    def test_rust_build_must_be_locked_and_network_disabled(self):
        rust = self.schema["properties"]["rust"]["properties"]
        self.assertIs(True, rust["locked"]["const"])
        self.assertIs(True, rust["network_disabled"]["const"])
        self.assertIn("cargo_lock_sha256", self.schema["properties"]["rust"]["required"])
        self.assertIn("artifact_sha256", self.schema["properties"]["rust"]["required"])

    def test_publication_and_namespace_mutation_are_disabled(self):
        publication = self.schema["properties"]["publication"]["properties"]
        self.assertIs(False, publication["published"]["const"])
        self.assertIs(False, publication["provider_write"]["const"])
        self.assertIs(False, publication["namespace_mutated"]["const"])

if __name__ == "__main__":
    unittest.main()
