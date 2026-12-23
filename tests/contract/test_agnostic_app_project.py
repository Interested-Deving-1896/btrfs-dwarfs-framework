import json
import re
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas/agnostic-app-project/v1/project.schema.json"
SAMPLE = ROOT / "examples/agnostic-app-project/projectcenter.json"


sys.path.insert(0, str(ROOT / "integrations" / "agnostic-app-project"))
import engine


class AgnosticAppProjectContractTests(unittest.TestCase):
    def test_schema_and_sample_are_valid_json(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(schema["type"], "object")
        self.assertEqual(sample["schema_version"], "1.0")

    def test_sample_satisfies_shared_required_and_enum_contract(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
        for key in schema["required"]:
            self.assertIn(key, sample)
        for key, definition in schema["properties"].items():
            if key in sample and "enum" in definition:
                self.assertIn(sample[key], definition["enum"])
        self.assertEqual(sample["project_type"], "ide")
        self.assertEqual(sample["build"]["system"], "gnustep-make")
        self.assertRegex(sample["source"]["revision"], r"^[0-9a-f]{40}$")
        self.assertEqual(sample["license"]["expression"], "GPL-3.0-only")

    def test_engine_emits_plan_without_execution(self):
        sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
        plan = engine.build_plan(sample)
        self.assertEqual(plan["mode"], "plan-only")
        self.assertFalse(plan["writes_performed"])
        self.assertFalse(plan["network_access"])
        self.assertFalse(plan["runtime_activation"])

    def test_engine_rejects_branch_names_as_source_pins(self):
        sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
        sample["source"]["revision"] = "master"
        with self.assertRaises(ValueError):
            engine.validate(sample)

    def test_no_unpinned_source_reference(self):
        sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(sample["source"]["revision"], sample["provenance"]["upstream_revision"])


if __name__ == "__main__":
    unittest.main()
