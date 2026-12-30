import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas/bdfs/aikme-governance-record.schema.json").read_text())


class AikmeGovernanceContractTests(unittest.TestCase):
    def test_record_is_closed_and_requires_opaque_refs(self):
        self.assertFalse(SCHEMA["additionalProperties"])
        self.assertIn("subject_ref", SCHEMA["required"])
        self.assertIn("key_ref", SCHEMA["required"])

    def test_plaintext_key_material_is_never_exposed_to_bdfs(self):
        custody = SCHEMA["properties"]["custody"]["properties"]
        self.assertEqual(custody["plaintext_exposed_to_bdfs"], {"const": False})

    def test_operations_are_governance_only(self):
        scopes = SCHEMA["properties"]["authorization"]["properties"]["scope"]["items"]["enum"]
        self.assertEqual(set(scopes), {
            "read-redacted-metadata", "audit-custody", "plan-rotation",
            "validate-policy", "synthetic-test"
        })
        for forbidden in ("generate-key", "recover-key", "export-key", "clone-key",
                          "extract-imsi", "capture-imsi", "track-subscriber"):
            self.assertNotIn(forbidden, scopes)

    def test_lifecycle_does_not_claim_secret_operations(self):
        states = SCHEMA["properties"]["lifecycle_state"]["enum"]
        self.assertIn("rotation-pending", states)
        self.assertNotIn("key-generated", states)
        self.assertNotIn("key-recovered", states)

    def test_schema_rejects_sensitive_field_names(self):
        pattern = SCHEMA["propertyNames"]["not"]["pattern"]
        for term in ("[iI][mM][sS][iI]", "[kK][iI]", "[oO][pP][cC]",
                     "[eE][kK][iI]", "[iI][cC][cC][iI][dD]", "[eE][iI][dD]",
                     "[pP][iI][nN]", "[pP][uU][kK]", "[sS][eE][cC][rR][eE][t]"):
            self.assertIn(term, pattern)

    def test_every_record_requires_policy_and_authorization_evidence(self):
        self.assertIn("policy_ref", SCHEMA["required"])
        auth = SCHEMA["properties"]["authorization"]
        self.assertTrue(set(auth["required"]) >= {"purpose", "approval_ref", "expires_at", "scope"})


if __name__ == "__main__":
    unittest.main()
