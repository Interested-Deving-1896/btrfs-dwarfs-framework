import json
import pathlib
import unittest

from jsonschema import Draft202012Validator, FormatChecker

ROOT = pathlib.Path(__file__).resolve().parents[2]
PROVIDER = json.loads((ROOT / "schemas/bdfs/sim-provider.schema.json").read_text())
PROFILE = json.loads((ROOT / "schemas/bdfs/sim-profile-record.schema.json").read_text())


def synthetic_profile():
    return {
        "record_id": "profile.synthetic.001",
        "device_ref": "device-ref-synthetic-001",
        "profile_ref": "profile-ref-synthetic-001",
        "profile_kind": "software-sim-test-profile",
        "state": "not-tested",
        "provider_id": "bdfs.aesme.synthetic",
        "provenance": {
            "source_revision": "a" * 40,
            "observed_at": "2026-12-29T00:00:00Z"
        },
        "replication": {
            "mode": "metadata-mirror",
            "credential_material_present": False,
            "operator_authorized": False
        }
    }


class SimEngineContractTests(unittest.TestCase):
    def setUp(self):
        Draft202012Validator.check_schema(PROFILE)
        Draft202012Validator.check_schema(PROVIDER)
        self.profile_validator = Draft202012Validator(
            PROFILE, format_checker=FormatChecker()
        )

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

    def test_profile_schema_accepts_synthetic_record_and_legitimate_field_names(self):
        self.assertTrue(self.profile_validator.is_valid(synthetic_profile()))
        names = set(PROFILE["properties"])
        self.assertTrue(names.isdisjoint({"imsi", "iccid", "eid", "Ki", "OPc", "eKi"}))
        self.assertIn("profile_kind", names)

    def test_profile_record_rejects_sensitive_field_names(self):
        for field in ("imsi", "IMSI", "iccid", "eid", "Ki", "OPc", "eKi",
                      "activation_code", "matching_id", "confirmation-code",
                      "profile_package", "private_key", "apdu_secret",
                      "authentication_vector", "subscriber_identifier"):
            record = synthetic_profile()
            record[field] = "synthetic-placeholder"
            self.assertFalse(self.profile_validator.is_valid(record), field)

    def test_profile_record_never_contains_credential_material(self):
        replication = PROFILE["properties"]["replication"]["properties"]
        self.assertEqual(replication["credential_material_present"], {"const": False})

    def test_operator_authorized_transfer_requires_authorization(self):
        record = synthetic_profile()
        record["replication"] = {
            "mode": "operator-authorized-transfer",
            "credential_material_present": False,
            "operator_authorized": False
        }
        self.assertFalse(self.profile_validator.is_valid(record))
        record["replication"]["operator_authorized"] = True
        self.assertTrue(self.profile_validator.is_valid(record))

    def test_profile_state_does_not_claim_live_connectivity(self):
        states = PROFILE["properties"]["state"]["enum"]
        self.assertIn("not-tested", states)
        self.assertIn("unknown", states)
        self.assertNotIn("connected", states)


if __name__ == "__main__":
    unittest.main()
