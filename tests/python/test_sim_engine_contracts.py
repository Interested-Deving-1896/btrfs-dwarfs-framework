import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
PROVIDER = json.loads((ROOT / "schemas/bdfs/sim-provider.schema.json").read_text())
PROFILE = json.loads((ROOT / "schemas/bdfs/sim-profile-record.schema.json").read_text())


class SimEngineContractTests(unittest.TestCase):
    def test_provider_is_disabled_by_default(self):
        self.assertEqual(PROVIDER["properties"]["enabled"], {"const": False})
        self.assertEqual(PROVIDER["properties"]["safety"]["properties"]["default_mode"], {"const": "disabled"})

    def test_provider_forbids_credential_export_and_cloning(self):
        safety = PROVIDER["properties"]["safety"]["properties"]
        self.assertEqual(safety["credential_export_supported"], {"const": False})
        self.assertEqual(safety["credential_cloning_supported"], {"const": False})

    def test_provider_requires_user_and_operator_authorization(self):
        safety = PROVIDER["properties"]["safety"]["properties"]
        self.assertEqual(safety["operator_authorization_required"], {"const": True})
        self.assertEqual(safety["user_consent_required"], {"const": True})

    def test_provider_operations_are_allowlisted(self):
        operations = PROVIDER["properties"]["operations"]["items"]["enum"]
        self.assertIn("read-inventory", operations)
        self.assertIn("transfer-profile", operations)
        self.assertNotIn("clone-credentials", operations)

    def test_profile_records_separate_mirror_from_transfer(self):
        modes = PROFILE["properties"]["replication"]["properties"]["mode"]["enum"]
        self.assertEqual(modes, ["none", "metadata-mirror", "opaque-backup-reference", "operator-authorized-transfer"])

    def test_profile_record_never_contains_credential_material(self):
        replication = PROFILE["properties"]["replication"]["properties"]
        self.assertEqual(replication["credential_material_present"], {"const": False})
        self.assertIn("propertyNames", PROFILE)
        pattern = PROFILE["propertyNames"]["not"]["pattern"]
        for term in ("[iI][mM][sS][iI]", "[iI][cC][cC][iI][dD]", "[eE][iI][dD]", "[kK][iI]", "[pP][uU][kK]", "[pP][iI][nN]", "[aA][cC][tT][iI][vV][aA][tT][iI][oO][nN]", "[pP][rR][iI][vV][aA][tT][eE]"):
            self.assertIn(term, pattern)

    def test_profile_state_does_not_claim_live_connectivity(self):
        states = PROFILE["properties"]["state"]["enum"]
        self.assertIn("not-tested", states)
        self.assertIn("unknown", states)
        self.assertNotIn("connected", states)


if __name__ == "__main__":
    unittest.main()
