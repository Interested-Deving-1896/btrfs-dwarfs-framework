import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas/userspace-target-profile-v1.schema.json"
FIXTURE = ROOT / "tests/fixtures/userspace-target-profile-v1.json"
VALIDATOR = ROOT / "scripts/validate-userspace-target-profile.py"


class TargetProfileTests(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads(SCHEMA.read_text())
        self.profile = json.loads(FIXTURE.read_text())
        from jsonschema import Draft202012Validator, FormatChecker
        self.validator = Draft202012Validator(self.schema, format_checker=FormatChecker())

    def test_schema_is_valid_and_fixture_passes(self):
        from jsonschema import Draft202012Validator
        Draft202012Validator.check_schema(self.schema)
        self.assertEqual([], list(self.validator.iter_errors(self.profile)))

    def test_unknown_architecture_fails_closed(self):
        item = copy.deepcopy(self.profile)
        item["architecture"] = "mystery64"
        self.assertTrue(list(self.validator.iter_errors(item)))

    def test_cross_build_requires_sysroot_digest(self):
        item = copy.deepcopy(self.profile)
        item["toolchain"] = {"compiler": "gcc", "version": "14", "strategy": "cross-toolchain-sysroot"}
        self.assertTrue(list(self.validator.iter_errors(item)))

    def test_supported_requires_positive_evidence_and_timestamp(self):
        item = copy.deepcopy(self.profile)
        item["support"] = {"state": "supported", "evidence_level": "metadata", "evidence": []}
        self.assertTrue(list(self.validator.iter_errors(item)))

    def test_unavailable_may_not_claim_build_evidence(self):
        item = copy.deepcopy(self.profile)
        item["support"] = {"state": "unavailable", "evidence_level": "build", "evidence": []}
        self.assertEqual([], list(self.validator.iter_errors(item)))


    def test_kde_neon_profile_declares_edition_and_actual_ubuntu_base(self):
        neon = json.loads((ROOT / "tests/fixtures/kde-neon-user-target-profile-v1.json").read_text())
        self.assertEqual([], list(self.validator.iter_errors(neon)))
        self.assertEqual("kde-neon", neon["distribution"])
        self.assertEqual("user", neon["edition"])
        self.assertEqual("ubuntu", neon["base_distribution"])
        self.assertEqual("noble", neon["base_release"])
        self.assertEqual("source-available-untested", neon["support"]["state"])

    def test_kde_neon_without_explicit_base_is_rejected(self):
        neon = json.loads((ROOT / "tests/fixtures/kde-neon-user-target-profile-v1.json").read_text())
        del neon["base_release"]
        self.assertTrue(list(self.validator.iter_errors(neon)))

    def test_cli_reports_valid_fixture(self):
        result = subprocess.run([sys.executable, str(VALIDATOR), str(FIXTURE)], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("debian/trixie/amd64/userspace-tools", result.stdout)


if __name__ == "__main__":
    unittest.main()
