import copy
import json
import pathlib
import re
import unittest

from jsonschema import Draft202012Validator, FormatChecker

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas/bdfs/aikme-governance-record.schema.json").read_text())


def synthetic_record():
    return {
        "record_id": "aikme.synthetic.001",
        "subject_ref": "subject-ref-synthetic-001",
        "key_ref": "vault-ref-synthetic-001",
        "provider_id": "bdfs.aikme.synthetic",
        "lifecycle_state": "active",
        "algorithm_suite": "synthetic-suite-v1",
        "key_version_ref": "key-version-synthetic-001",
        "policy_ref": "policy.synthetic.001",
        "custody": {
            "external_boundary": "synthetic-test",
            "attestation_ref": "attestation.synthetic.001",
            "plaintext_exposed_to_bdfs": False,
            "last_attested_at": "2026-12-29T00:00:00Z"
        },
        "authorization": {
            "purpose": "offline synthetic contract validation",
            "approval_ref": "approval.synthetic.001",
            "expires_at": "2030-01-01T00:00:00Z",
            "scope": ["validate-policy", "synthetic-test"]
        },
        "provenance": {
            "source_revision": "a" * 40,
            "observed_at": "2026-12-29T00:00:00Z",
            "evidence_ref": "evidence.synthetic.001"
        }
    }


class AikmeGovernanceContractTests(unittest.TestCase):
    def setUp(self):
        Draft202012Validator.check_schema(SCHEMA)
        self.validator = Draft202012Validator(
            SCHEMA, format_checker=FormatChecker()
        )

    def test_schema_is_valid_draft_2020_12(self):
        Draft202012Validator.check_schema(SCHEMA)

    def test_valid_synthetic_governance_record_passes(self):
        self.assertTrue(self.validator.is_valid(synthetic_record()))

    def test_record_is_closed_and_requires_opaque_refs(self):
        self.assertFalse(SCHEMA["additionalProperties"])
        self.assertIn("subject_ref", SCHEMA["required"])
        self.assertIn("key_ref", SCHEMA["required"])
        self.assertTrue(self.validator.is_valid(synthetic_record()))

    def test_plaintext_key_material_is_never_exposed_to_bdfs(self):
        custody = SCHEMA["properties"]["custody"]["properties"]
        self.assertEqual(custody["plaintext_exposed_to_bdfs"], {"const": False})
        record = synthetic_record()
        record["custody"]["plaintext_exposed_to_bdfs"] = True
        self.assertFalse(self.validator.is_valid(record))

    def test_operations_are_governance_only(self):
        scopes = SCHEMA["properties"]["authorization"]["properties"]["scope"]["items"]["enum"]
        self.assertEqual(set(scopes), {
            "read-redacted-metadata", "audit-custody", "plan-rotation",
            "validate-policy", "synthetic-test"
        })
        for forbidden in ("generate-key", "recover-key", "export-key", "clone-key",
                          "extract-imsi", "capture-imsi", "track-subscriber"):
            self.assertNotIn(forbidden, scopes)
        record = synthetic_record()
        record["authorization"]["scope"] = ["extract-imsi"]
        self.assertFalse(self.validator.is_valid(record))

    def test_lifecycle_does_not_claim_secret_operations(self):
        states = SCHEMA["properties"]["lifecycle_state"]["enum"]
        self.assertIn("rotation-pending", states)
        self.assertNotIn("key-generated", states)
        self.assertNotIn("key-recovered", states)

    def test_schema_rejects_sensitive_field_names_without_false_substring_matches(self):
        record = synthetic_record()
        record["imsi"] = "synthetic-placeholder"
        self.assertFalse(self.validator.is_valid(record))
        record = synthetic_record()
        record["Ki"] = "synthetic-placeholder"
        self.assertFalse(self.validator.is_valid(record))

        # The denylist matches complete property names, not harmless substrings.
        pattern = SCHEMA["propertyNames"]["not"]["pattern"]
        self.assertIsNotNone(re.search(pattern, "imsi"))
        self.assertIsNotNone(re.search(pattern, "Ki"))
        self.assertIsNone(re.search(pattern, "tracking_id"))
        self.assertIsNone(re.search(pattern, "key_ref"))

    def test_every_record_requires_policy_and_authorization_evidence(self):
        self.assertIn("policy_ref", SCHEMA["required"])
        auth = SCHEMA["properties"]["authorization"]
        self.assertTrue(set(auth["required"]) >= {
            "purpose", "approval_ref", "expires_at", "scope"
        })
        record = synthetic_record()
        del record["authorization"]["approval_ref"]
        self.assertFalse(self.validator.is_valid(record))

    def test_unknown_fields_and_provider_domains_fail_closed(self):
        record = synthetic_record()
        record["unreviewed_payload"] = "must-not-pass"
        self.assertFalse(self.validator.is_valid(record))
        record = synthetic_record()
        record["provider_id"] = "bdfs.aesme.wrong-domain"
        self.assertFalse(self.validator.is_valid(record))


if __name__ == "__main__":
    unittest.main()
