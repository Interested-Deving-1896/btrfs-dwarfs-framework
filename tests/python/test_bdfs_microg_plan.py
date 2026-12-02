"""Tests for the deterministic, read-only MicroG integration planner."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-microg-plan.py"
SPEC = importlib.util.spec_from_file_location("bdfs_microg_plan", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def manifest():
    return {
        "schema_version": "1.0",
        "target_id": "lineage-arm64-test",
        "android_api_level": 35,
        "rom_lineage": "lineageos",
        "abi": "arm64-v8a",
        "signing_model": "privileged-extension",
        "components": [
            {"id": "gmscore", "repository": MODULE.COMPONENTS["gmscore"],
             "revision": "a" * 40, "selected": True},
            {"id": "unifiednlp", "repository": MODULE.COMPONENTS["unifiednlp"],
             "revision": "b" * 40, "selected": False},
        ],
    }


class MicroGPlanTests(unittest.TestCase):
    def test_plan_is_deterministic_and_non_executable(self):
        data = manifest()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            loaded = MODULE.load_manifest(path)
        first = MODULE.make_plan(loaded)
        second = MODULE.make_plan(loaded)
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))
        self.assertTrue(first["plan_only"])
        self.assertFalse(first["executable"])
        self.assertFalse(first["execution_performed"])
        self.assertEqual(first["selected_components"][0]["id"], "gmscore")
        self.assertEqual(first["not_selected_components"][0]["id"], "unifiednlp")
        self.assertEqual(first["qualification"], "unverified")

    def test_rejects_unpinned_or_mismatched_sources(self):
        data = manifest()
        data["components"][0]["revision"] = "main"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_manifest(path)
        data = manifest()
        data["components"][0]["repository"] = "https://example.invalid/attacker"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_manifest(path)

    def test_rejects_safetynet_fix_as_unknown_component(self):
        data = manifest()
        data["components"].append({
            "id": "safetynet-fix",
            "repository": "https://github.com/Interested-Deving-1896/safetynet-fix",
            "revision": "c" * 40,
            "selected": True,
        })
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_manifest(path)

    def test_requires_selected_gmscore(self):
        data = manifest()
        data["components"][0]["selected"] = False
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_manifest(path)

    def test_example_manifest_is_valid_and_pinned(self):
        example = Path(__file__).resolve().parents[2] / "integrations" / "microg" / "target.example.json"
        loaded = MODULE.load_manifest(example)
        plan = MODULE.make_plan(loaded)
        self.assertEqual(plan["selected_components"][0]["id"], "gmscore")
        self.assertTrue(all(len(item["revision"]) == 40 for item in plan["selected_components"]))

    def test_plan_includes_valid_bdfs_blended_namespace(self):
        from jsonschema import Draft202012Validator

        root = Path(__file__).resolve().parents[2]
        schema = json.loads((root / "schemas/bdfs/android-microg-namespace.schema.json").read_text(encoding="utf-8"))
        example = json.loads((root / "integrations/microg/namespace.example.json").read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(example)

        data = manifest()
        plan = MODULE.make_plan(data)
        namespace = plan["namespace"]
        Draft202012Validator(schema).validate(namespace)
        self.assertEqual(namespace["mount_model"], "bdfs-blend")
        self.assertEqual(namespace["layers"][0]["backend"], "btrfs")
        self.assertEqual(namespace["layers"][0]["access"], "read-write")
        self.assertEqual(namespace["layers"][1]["backend"], "dwarfs")
        self.assertEqual(namespace["layers"][1]["access"], "read-only")
        self.assertFalse(namespace["policy"]["allow_unverified_artifacts_in_lower"])
        long_target = manifest()
        long_target["target_id"] = "x" * 64
        long_namespace = MODULE.make_plan(long_target)["namespace"]
        Draft202012Validator(schema).validate(long_namespace)
        self.assertEqual(
            {entry["state"] for entry in namespace["entries"] if entry["kind"] == "artifact-directory"},
            {"empty-until-verified"},
        )

    def test_rejects_duplicate_component_and_boolean_api_level(self):
        data = manifest()
        data["components"].append(dict(data["components"][0]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_manifest(path)
        data = manifest()
        data["android_api_level"] = True
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_manifest(path)


if __name__ == "__main__":
    unittest.main()
