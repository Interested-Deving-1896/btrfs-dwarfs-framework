import json
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
SCHEMA = ROOT / "Meta Mirror BDFS Blended Namespace/shared/btr-fs-git-source.schema.json"


class BtrFsGitSourceSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA.read_text(encoding="utf-8"))

    def test_contract_reuses_existing_bfg_submodule(self):
        backend = self.schema["properties"]["backend"]["properties"]
        self.assertEqual("integrations/btr-fs-git", backend["integration_path"]["const"])
        self.assertEqual("btr-fs-git", backend["integration_name"]["const"])
        self.assertEqual("local_commit", backend["operation"]["const"])

    def test_only_accepts_verified_rust_git_source(self):
        upstream = self.schema["properties"]["upstream_rust_git_source"]
        self.assertIn("format", upstream["required"])
        self.assertEqual("fsa-rust-git-source-v1", upstream["properties"]["format"]["const"])
        self.assertIn("full_chain_flush_run_id", upstream["required"])
        self.assertIn("rust_artifact_sha256", upstream["required"])

    def test_snapshot_plan_binds_subvolume_and_exact_revision(self):
        snapshot = self.schema["properties"]["snapshot"]
        self.assertTrue({"subvolume_id", "subvolume_path", "source_revision"} <= set(snapshot["required"]))
        self.assertEqual("^/", snapshot["properties"]["subvolume_path"]["pattern"])

    def test_plan_never_executes_or_mutates(self):
        self.assertEqual("plan_only", self.schema["properties"]["status"]["const"])
        execution = self.schema["properties"]["execution"]["properties"]
        for field in ("executed", "provider_write", "namespace_mutated", "published"):
            self.assertIs(False, execution[field]["const"])


if __name__ == "__main__":
    unittest.main()
