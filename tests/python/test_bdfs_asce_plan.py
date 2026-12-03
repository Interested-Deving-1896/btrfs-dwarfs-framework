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

    def test_placeholder_and_non_commit_revisions_rejected(self):
        for revision in ("REPLACE_WITH_COMMIT", "main", "v1.2.3", "0123"):
            with self.subTest(revision=revision):
                self.target["adapters"][0]["revision"] = revision
                with self.assertRaisesRegex(ValueError, "immutable 40- or 64-character Git commit"):
                    MODULE.build_plan(self.target)

    def test_accepts_sha1_and_sha256_commit_revisions(self):
        self.target["adapters"][0]["revision"] = "a" * 40
        self.assertTrue(MODULE.build_plan(self.target)["plan_only"])
        self.target["adapters"][0]["revision"] = "b" * 64
        self.assertTrue(MODULE.build_plan(self.target)["plan_only"])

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

    def test_policy_requests_never_enable_execution(self):
        self.target["policy"]["allow_read"] = True
        self.target["policy"]["allow_network"] = True
        plan = MODULE.build_plan(self.target)
        self.assertTrue(plan["operation_gates"]["read"]["requested_by_policy"])
        self.assertEqual(
            plan["operation_gates"]["read"]["status"],
            "blocked-execution-not-implemented",
        )
        self.assertFalse(plan["operation_gates"]["read"]["execution_available"])
        self.assertEqual(
            plan["operation_gates"]["write"]["status"],
            "disabled-by-policy",
        )
        self.assertFalse(plan["executable"])

    def test_qualified_label_does_not_enable_execution(self):
        self.target["adapters"][0]["qualification"] = "qualified"
        plan = MODULE.build_plan(self.target)
        self.assertTrue(plan["adapters"][0]["qualified"])
        self.assertFalse(plan["executable"])


if __name__ == "__main__":
    unittest.main()
