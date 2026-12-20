"""Standard-library guard for the draft BDFS assessment contract.

This is deliberately not advertised as a complete JSON Schema validator.
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas/bdfs/security-assessment-evidence.schema.json"
VALID = ROOT / "tests/fixtures/security-assessment/valid-artex-fixture.json"
INVALID = ROOT / "tests/fixtures/security-assessment/invalid-missing-required-fields.json"


class SecurityAssessmentContractTests(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads(SCHEMA.read_text(encoding="utf-8"))

    def test_schema_declares_draft_2020_12_and_strict_root(self):
        self.assertEqual(
            self.schema["$schema"],
            "https://json-schema.org/draft/2020-12/schema",
        )
        self.assertFalse(self.schema["additionalProperties"])
        self.assertIn("qualification", self.schema["required"])

    def test_new_records_are_unqualified_in_fixture(self):
        fixture = json.loads(VALID.read_text(encoding="utf-8"))
        self.assertEqual(fixture["qualification"]["status"], "unqualified")
        self.assertEqual(fixture["schema_version"], "0.1.0-draft")
        self.assertEqual(fixture["provider"]["id"], "artex")
        self.assertTrue(fixture["provenance"]["mapper_id"])
        self.assertEqual(fixture["findings"][0]["source_values"]["severity"], "informational")
        self.assertTrue(fixture["provenance"]["retrieved_at"])

    def test_qualified_records_require_review_provenance_in_schema(self):
        qualification = self.schema["$defs"]["qualification"]
        condition = qualification["allOf"][0]
        self.assertEqual(
            condition["then"]["required"],
            ["reviewed_at", "reviewer", "policy_id"],
        )

    def test_evidence_requires_sha256_digest(self):
        evidence = self.schema["$defs"]["evidence_reference"]
        self.assertIn("digest", evidence["required"])
        self.assertEqual(
            evidence["properties"]["digest"]["pattern"],
            "^sha256:[A-Fa-f0-9]{64}$",
        )

    def test_negative_fixture_exercises_required_field_and_qualification_gaps(self):
        fixture = json.loads(INVALID.read_text(encoding="utf-8"))
        required = set(self.schema["required"])
        self.assertTrue(required - set(fixture))
        self.assertEqual(fixture["subjects"], [])
        self.assertEqual(fixture["qualification"]["status"], "qualified")
        self.assertNotIn("reviewer", fixture["qualification"])

    def test_assessment_arrays_have_explicit_resource_bounds(self):
        self.assertEqual(self.schema["properties"]["subjects"]["maxItems"], 256)
        self.assertEqual(self.schema["properties"]["findings"]["maxItems"], 10000)
        self.assertEqual(
            self.schema["$defs"]["finding"]["properties"]["evidence"]["maxItems"],
            1000,
        )
        coverage = self.schema["$defs"]["coverage"]["properties"]
        self.assertEqual(coverage["included"]["maxItems"], 1000)
        self.assertEqual(coverage["excluded"]["maxItems"], 1000)
        self.assertEqual(coverage["limitations"]["maxItems"], 256)
        self.assertEqual(
            self.schema["$defs"]["qualification"]["properties"]["reasons"]["maxItems"],
            256,
        )

    def test_schema_disallows_unbounded_provider_extension_values(self):
        extensions = self.schema["properties"]["extensions"]
        self.assertEqual(extensions["additionalProperties"], {"type": "object"})
        self.assertIn("propertyNames", extensions)


if __name__ == "__main__":
    unittest.main()
