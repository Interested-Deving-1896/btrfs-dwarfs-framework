import json
import unittest
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]

class CARArtifactManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads((ROOT / "schemas/bdfs/car-artifact-manifest.schema.json").read_text())
        cls.fixture = json.loads((ROOT / "tests/fixtures/car-artifact-manifest.synthetic.json").read_text())

    def test_schema_and_fixture_validate(self):
        Draft202012Validator.check_schema(self.schema)
        Draft202012Validator(self.schema).validate(self.fixture)

    def test_network_and_provider_mutations_fail_closed(self):
        policy = self.fixture["publication_policy"]
        self.assertTrue(all(value is False for value in policy.values()))

    def test_manifest_does_not_claim_block_verification(self):
        self.assertEqual(self.fixture["verification"]["state"], "metadata_checked")
        self.assertIsNone(self.fixture["verification"]["verified_at"])

    def test_path_traversal_is_rejected(self):
        bad = json.loads(json.dumps(self.fixture))
        bad["artifact"]["source_path"] = "../private/secret"
        with self.assertRaises(Exception):
            Draft202012Validator(self.schema).validate(bad)

if __name__ == "__main__":
    unittest.main()
