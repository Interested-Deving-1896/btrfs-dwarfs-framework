import copy
import json
import unittest
import importlib.util
from pathlib import Path

PLANNER = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-ase-plan.py"
SPEC = importlib.util.spec_from_file_location("bdfs_ase_plan", PLANNER)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
plan = MODULE.plan

EXAMPLE = Path("integrations/esim/target.example.json")


class AsePlanTests(unittest.TestCase):
    def setUp(self):
        self.target = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_example_is_blocked_and_never_executes(self):
        result = plan(self.target)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["errors"], [])
        self.assertTrue(result["plan_only"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["profile_download_or_mutation_performed"])

    def test_placeholder_revision_is_rejected(self):
        target = copy.deepcopy(self.target)
        target["adapters"][0]["revision"] = "0" * 40
        result = plan(target)
        self.assertTrue(any("placeholder" in error for error in result["errors"]))

    def test_duplicate_adapter_ids_are_rejected(self):
        target = copy.deepcopy(self.target)
        target["adapters"].append(copy.deepcopy(target["adapters"][0]))
        result = plan(target)
        self.assertTrue(any("duplicate adapter id" in error for error in result["errors"]))

    def test_qualified_capability_requires_evidence(self):
        target = copy.deepcopy(self.target)
        adapter = target["adapters"][0]
        adapter["qualification"] = "qualified"
        result = plan(target)
        self.assertTrue(any("requires evidence" in error for error in result["errors"]))

    def test_declared_capability_is_not_qualified(self):
        result = plan(self.target)
        self.assertIn("profile.install", result["declared_but_unqualified_capabilities"])
        self.assertNotIn("profile.install", result["qualified_capabilities"])

    def test_secret_refs_must_be_external(self):
        target = copy.deepcopy(self.target)
        target["adapters"][0]["secret_refs"] = ["plain-text-secret"]
        result = plan(target)
        self.assertTrue(any("external secret provider" in error for error in result["errors"]))

    def test_all_gates_and_qualified_adapters_still_do_not_execute(self):
        target = copy.deepcopy(self.target)
        target["policy"] = {key: True for key in target["policy"]}
        target["required_capabilities"] = sorted({cap for adapter in target["adapters"] for cap in adapter["capabilities"]})
        for adapter in target["adapters"]:
            adapter["qualification"] = "qualified"
            adapter["evidence"] = ["https://example.invalid/evidence"]
        result = plan(target)
        self.assertEqual(result["status"], "supported")
        self.assertFalse(result["executable"])
        self.assertFalse(result["execution_performed"])


if __name__ == "__main__":
    unittest.main()
