"""Negative and positive checks for the optional IES registration contract."""
import importlib.util
import unittest
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "validate-ies-integration.py"
SPEC = importlib.util.spec_from_file_location("validate_ies_integration", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class IESIntegrationContractTests(unittest.TestCase):
    def setUp(self):
        self.data = yaml.safe_load(
            (ROOT / "integrations/incus-engine-subsystem/integration.yml").read_text(encoding="utf-8")
        )

    def test_current_registration_is_valid_and_non_delegating(self):
        self.assertTrue(MODULE.validate(self.data))

    def test_rejects_required_provider(self):
        data = self.data.copy()
        data["integration"] = dict(data["integration"])
        data["integration"]["relationship"] = dict(data["integration"]["relationship"])
        data["integration"]["relationship"]["mode"] = "required"
        with self.assertRaises(ValueError):
            MODULE.validate(data)

    def test_rejects_implicit_runtime_api_claim(self):
        data = self.data.copy()
        data["integration"] = dict(data["integration"])
        data["integration"]["relationship"] = dict(data["integration"]["relationship"])
        data["integration"]["relationship"]["runtime_api"] = "http"
        with self.assertRaises(ValueError):
            MODULE.validate(data)

    def test_rejects_enabled_runtime_delegation(self):
        data = self.data.copy()
        data["integration"] = dict(data["integration"])
        data["integration"]["safety"] = dict(data["integration"]["safety"])
        data["integration"]["safety"]["delegate_operations"] = True
        with self.assertRaises(ValueError):
            MODULE.validate(data)

    def test_rejects_disabled_fail_closed_policy(self):
        data = self.data.copy()
        data["integration"] = dict(data["integration"])
        data["integration"]["safety"] = dict(data["integration"]["safety"])
        data["integration"]["safety"]["fail_closed_on_unknown_contract"] = False
        with self.assertRaises(ValueError):
            MODULE.validate(data)


if __name__ == "__main__":
    unittest.main()
