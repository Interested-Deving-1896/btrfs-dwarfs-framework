import copy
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
    def setUp(self):
        self.sample = json.loads(SAMPLE.read_text(encoding="utf-8"))

    def test_schema_and_sample_are_valid_json(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(schema["type"], "object")
        self.assertEqual(self.sample["schema_version"], "1.0")

    def test_sample_satisfies_shared_required_and_enum_contract(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        for key in schema["required"]:
            self.assertIn(key, self.sample)
        for key, definition in schema["properties"].items():
            if key in self.sample and "enum" in definition:
                self.assertIn(self.sample[key], definition["enum"])
        self.assertEqual(self.sample["project_type"], "ide")
        self.assertEqual(self.sample["build"]["system"], "gnustep-make")
        self.assertRegex(self.sample["source"]["revision"], r"^[0-9a-f]{40}$")
        self.assertEqual(self.sample["license"]["expression"], "GPL-3.0-only")

    def test_engine_emits_plan_without_execution(self):
        plan = engine.build_plan(self.sample)
        self.assertEqual(plan["mode"], "plan-only")
        self.assertFalse(plan["writes_performed"])
        self.assertFalse(plan["network_access"])
        self.assertFalse(plan["runtime_activation"])

    def test_engine_rejects_branch_names_as_source_pins(self):
        sample = copy.deepcopy(self.sample)
        sample["source"]["revision"] = "master"
        with self.assertRaises(ValueError):
            engine.validate(sample)

    def test_rejects_https_without_hostname_and_embedded_credentials(self):
        for url in ("https:///missing-host", "https://user:pass@example.org/project"):
            sample = copy.deepcopy(self.sample)
            sample["source"]["repository"] = url
            with self.subTest(url=url), self.assertRaises(ValueError):
                engine.validate(sample)

    def test_rejects_malformed_nested_values_without_traceback(self):
        mutations = (
            lambda d: d.update(name=None),
            lambda d: d.update(build=[]),
            lambda d: d["build"].update(targets="not-an-array"),
            lambda d: d.update(dependencies=["not-an-object"]),
            lambda d: d.update(dependencies=[{"name": [], "kind": "build"}]),
            lambda d: d.update(project_type=[]),
            lambda d: d["build"].update(system=[]),
            lambda d: d.update(dependencies=[{"name": "dep", "kind": []}]),
        )
        for mutate in mutations:
            sample = copy.deepcopy(self.sample)
            mutate(sample)
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                engine.validate(sample)

    def test_rejects_non_finite_build_options_and_non_array_outputs(self):
        mutations = (
            lambda d: d["build"].update(options={"not-a-number": float("nan")}),
            lambda d: d["build"].update(options={"infinity": float("inf")}),
            lambda d: d.update(outputs={"kind": "binary"}),
        )
        for mutate in mutations:
            data = copy.deepcopy(self.sample)
            mutate(data)
            with self.subTest(data=data), self.assertRaises(ValueError):
                engine.validate(data)

    def test_no_unpinned_source_reference(self):
        self.assertEqual(self.sample["source"]["revision"], self.sample["provenance"]["upstream_revision"])


    def test_rejects_unknown_fields_at_every_contract_level(self):
        mutations = (
            lambda d: d.update(untrusted_command="echo unsafe"),
            lambda d: d["source"].update(extra="value"),
            lambda d: d["license"].update(extra="value"),
            lambda d: d["build"].update(extra="value"),
            lambda d: d.update(dependencies=[{"name": "dep", "kind": "build", "extra": True}]),
            lambda d: d.update(outputs=[{"kind": "binary", "extra": True}]),
            lambda d: d.update(runtime={"extra": True}),
            lambda d: d.update(provenance={"extra": True}),
        )
        for mutate in mutations:
            sample = copy.deepcopy(self.sample)
            mutate(sample)
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                engine.validate(sample)

    def test_validates_optional_schema_sections(self):
        invalid_values = (
            lambda d: d.update(platforms=["linux", "linux"]),
            lambda d: d.update(architectures=["amd64", "amd64"]),
            lambda d: d["build"].update(options={"unsafe": None}),
            lambda d: d["source"].update(subdirectory=[]),
            lambda d: d["license"].update(license_files="COPYING"),
            lambda d: d.update(outputs=[{"kind": "unknown"}]),
            lambda d: d.update(runtime={"services": "not-an-array"}),
            lambda d: d.update(provenance={"patches": [1]}),
        )
        for mutate in invalid_values:
            sample = copy.deepcopy(self.sample)
            mutate(sample)
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                engine.validate(sample)


if __name__ == "__main__":
    unittest.main()
