import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas/agnostic-filesystem-composition/v1/filesystem-composition-contract.schema.json"

class FilesystemCompositionContractTests(unittest.TestCase):
    def test_schema_is_the_kport_canonical_contract(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(schema["properties"]["engine_id"]["const"], "agnostic-filesystem-composition")
        self.assertEqual(schema["properties"]["authorization"]["properties"]["execution_state"]["const"], "plan-only")

    def test_pkgfs_is_read_only_and_ordered(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        pkgfs = schema["allOf"][0]["then"]["properties"]
        self.assertEqual(pkgfs["mount"]["properties"]["mode"]["const"], "read-only")
        self.assertIs(pkgfs["policy"]["properties"]["allow_write"]["const"], False)
        self.assertEqual(pkgfs["policy"]["properties"]["conflict_policy"]["const"], "first-root-wins")

    def test_mergerfs_has_separate_policy_semantics(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        mergerfs = schema["allOf"][1]["then"]["properties"]
        self.assertEqual(mergerfs["policy"]["properties"]["conflict_policy"]["const"], "backend-defined")
        self.assertEqual(mergerfs["source"]["properties"]["license_spdx"]["const"], "ISC")

if __name__ == "__main__":
    unittest.main()
