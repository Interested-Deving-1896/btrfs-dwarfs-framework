"""Offline tests for the BDFS Native Runner discovery and transfer planner."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-native-runner.py"
SPEC = importlib.util.spec_from_file_location("bdfs_native_runner", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class NativeRunnerTests(unittest.TestCase):
    def make_root(self, root: Path):
        (root / "integrations" / "sample").mkdir(parents=True)
        (root / "integrations" / "sample" / "bdfs-sample.sh").write_text("#!/bin/sh\nexit 0\n")
        (root / ".gitmodules").write_text(
            '[submodule "integrations/upstream"]\n'
            '\tpath = integrations/upstream\n'
            '\turl = https://example.invalid/upstream.git\n'
        )
        (root / "integrations" / "upstream").mkdir()

    def test_discovery_classifies_adapter_and_submodule_without_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_root(root)
            manifest = {
                "schema_version": "1.0",
                "integration_id": "sample",
                "entrypoint": "bdfs-sample.sh",
                "declared_operations": ["export", "import"],
                "execution_policy": "disabled",
                "qualification": "unverified"
            }
            (root / "integrations" / "sample" / "bdfs-integration.json").write_text(json.dumps(manifest))
            result = MODULE.discover(root, "test-integrations")
            by_path = {entry["path"]: entry for entry in result["entries"]}
            self.assertEqual(by_path["sample"]["kind"], "native-adapter")
            self.assertEqual(by_path["sample"]["operations"]["execute"], "disabled")
            self.assertEqual(by_path["upstream"]["kind"], "upstream-submodule")
            self.assertEqual(by_path["upstream"]["source"]["url"], "https://example.invalid/upstream.git")

    def test_missing_manifest_is_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_root(root)
            result = MODULE.discover(root, "test-integrations")
            sample = next(x for x in result["entries"] if x["path"] == "sample")
            self.assertEqual(sample["qualification"], "manifest-required")
            plan = MODULE.plan_transfer("self-export", result, "a" * 40, "test-export")
            self.assertIn("sample", plan["blocked_entries"])

    def test_self_export_and_import_are_plan_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_root(root)
            inventory = MODULE.discover(root, "test-integrations")
            for operation in ("self-export", "self-import"):
                plan = MODULE.plan_transfer(operation, inventory, "b" * 40, "test-plan")
                self.assertEqual(plan["mode"], "plan-only")
                self.assertFalse(plan["safety"]["writes_performed"])
                self.assertFalse(plan["safety"]["mounts_performed"])
                self.assertFalse(plan["safety"]["commands_executed"])

    def test_rejects_short_or_non_hex_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_root(root)
            inventory = MODULE.discover(root, "test-integrations")
            with self.assertRaises(ValueError):
                MODULE.plan_transfer("self-export", inventory, "main", "test-plan")

    def test_rejects_unsafe_adapter_entrypoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_root(root)
            manifest = {
                "schema_version": "1.0",
                "integration_id": "sample",
                "entrypoint": "../escape.sh",
                "declared_operations": ["export"],
                "execution_policy": "disabled",
                "qualification": "unverified"
            }
            (root / "integrations" / "sample" / "bdfs-integration.json").write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                MODULE.discover(root, "test-integrations")


if __name__ == "__main__":
    unittest.main()
