import copy
import json
import pathlib
import unittest

from jsonschema import Draft202012Validator, FormatChecker

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "schemas/bdfs/aesme-aikme-link.schema.json").read_text())


def synthetic_link():
    return {
        "record_id": "link.synthetic.001",
        "profile_ref": "aesme-profile-ref-001",
        "governance_record_ref": "aikme-governance-ref-001",
        "profile_provider_id": "bdfs.aesme.synthetic",
        "governance_provider_id": "bdfs.aikme.synthetic",
        "relationship_state": "associated",
        "authorization": {
            "purpose": "synthetic contract validation",
            "approval_ref": "approval.synthetic.001",
            "expires_at": "2030-01-01T00:00:00Z"
        },
        "data_boundary": {
            "subscriber_identifier_present": False,
            "credential_material_present": False
        },
        "provenance": {
            "source_revision": "a" * 40,
            "observed_at": "2026-12-29T00:00:00Z",
            "evidence_ref": "evidence.synthetic.001"
        }
    }


class AesmeAikmeIntegrationContractTests(unittest.TestCase):
    def setUp(self):
        Draft202012Validator.check_schema(SCHEMA)
        self.validator = Draft202012Validator(
            SCHEMA, format_checker=FormatChecker()
        )

    def test_synthetic_opaque_link_is_valid(self):
        self.assertTrue(self.validator.is_valid(synthetic_link()))

    def test_raw_subscriber_identifier_field_is_rejected(self):
        record = synthetic_link()
        record["imsi"] = "synthetic-value-not-a-real-subscriber"
        self.assertFalse(self.validator.is_valid(record))

    def test_credential_material_exposure_is_rejected(self):
        record = synthetic_link()
        record["data_boundary"]["credential_material_present"] = True
        self.assertFalse(self.validator.is_valid(record))

    def test_unknown_fields_are_rejected(self):
        record = synthetic_link()
        record["unreviewed_payload"] = "must-not-pass"
        self.assertFalse(self.validator.is_valid(record))

    def test_provider_domains_cannot_be_crossed(self):
        record = synthetic_link()
        record["profile_provider_id"] = "bdfs.aikme.wrong-domain"
        self.assertFalse(self.validator.is_valid(record))


if __name__ == "__main__":
    unittest.main()
