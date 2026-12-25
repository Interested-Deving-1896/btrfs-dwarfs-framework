import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "integrations" / "agnostic-sovereign-network-engine" / "fixtures" / "zerotier-incident-PEAUZTB.json"
DOC = ROOT / "integrations" / "agnostic-sovereign-network-engine" / "zerotier-service-health.md"


class ZeroTierServiceHealthContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.doc = DOC.read_text(encoding="utf-8")

    def test_incident_identity_and_vendor_evidence(self):
        incident = self.data["incident"]
        self.assertEqual(incident["id"], "PEAUZTB")
        self.assertEqual(incident["detected_date"], "2026-12-21")
        self.assertEqual(incident["preliminary_access_window"], {
            "start": "2026-12-18", "end": "2026-12-22"
        })
        self.assertIn("Controller Pool", incident["affected_services"])
        self.assertIn("Identity Management", incident["affected_services"])
        self.assertTrue(any("cannot confirm" in item for item in incident["vendor_confirmed_statements"]))

    def test_community_signal_is_not_authoritative(self):
        signal = self.data["community_signal"]
        self.assertEqual(signal["evidence_class"], "unverified_community_report")
        self.assertTrue(signal["may_raise_alert"])
        self.assertFalse(signal["may_confirm_vendor_incident"])
        self.assertFalse(signal["may_authorize_remediation"])

    def test_no_automatic_remediation(self):
        policy = self.data["policy"]
        self.assertEqual(policy["mode"], "read-only")
        self.assertTrue(policy["operator_review_required"])
        for key, value in policy.items():
            if key.startswith("automatic_"):
                self.assertFalse(value, key)

    def test_document_preserves_ownership_and_safety_boundaries(self):
        self.assertIn("BDFS / ASNE", self.doc)
        self.assertIn("FSA", self.doc)
        self.assertIn("KPort", self.doc)
        self.assertIn("never automatically", self.doc.lower())
        self.assertIn("community", self.doc.lower())


if __name__ == "__main__":
    unittest.main()
