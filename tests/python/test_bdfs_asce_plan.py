import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "bdfs_asce_plan", ROOT / "scripts" / "bdfs-asce-plan.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class AscePlanTests(unittest.TestCase):
    def setUp(self):
        self.target = json.loads(
            (ROOT / "integrations/cloud/target.example.json").read_text()
        )
        for adapter in self.target["adapters"]:
            adapter["revision"] = "0123456789abcdef0123456789abcdef01234567"

    def test_plan_is_strictly_read_only(self):
        plan = MODULE.build_plan(self.target)
        self.assertTrue(plan["plan_only"])
        self.assertFalse(plan["executable"])
        self.assertFalse(plan["execution_performed"])
        self.assertFalse(plan["network_access_performed"])
        self.assertFalse(plan["authentication_performed"])
        self.assertFalse(plan["data_read_or_written"])
        self.assertFalse(plan["sharing_or_federation_performed"])
        self.assertFalse(plan["pinning_or_replication_performed"])
        self.assertFalse(plan["migration_or_deployment_performed"])

    def test_declared_is_not_qualified(self):
        plan = MODULE.build_plan(self.target)
        self.assertTrue(all(not item["qualified"] for item in plan["adapters"]))

    def test_placeholder_revision_rejected(self):
        self.target["adapters"][0]["revision"] = "REPLACE_WITH_COMMIT"
        with self.assertRaisesRegex(ValueError, "immutable commit"):
            MODULE.build_plan(self.target)

    def test_duplicate_adapter_id_rejected(self):
        self.target["adapters"][1]["id"] = self.target["adapters"][0]["id"]
        with self.assertRaisesRegex(ValueError, "unique"):
            MODULE.build_plan(self.target)

    def test_external_secret_reference_only(self):
        self.target["adapters"][0]["secret_ref"] = "https://example.invalid/token"
        with self.assertRaisesRegex(ValueError, "external reference"):
            MODULE.build_plan(self.target)
        self.target["adapters"][0]["secret_ref"] = "vault://asce/provider/token"
        self.assertTrue(MODULE.build_plan(self.target)["plan_only"])

    def test_qualified_label_does_not_enable_execution(self):
        self.target["adapters"][0]["qualification"] = "qualified"
        plan = MODULE.build_plan(self.target)
        self.assertTrue(plan["adapters"][0]["qualified"])
        self.assertFalse(plan["executable"])


if __name__ == "__main__":
    unittest.main()
