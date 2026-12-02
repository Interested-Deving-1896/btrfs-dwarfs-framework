"""Tests for the fail-closed platform-agnostic MicroG capability resolver."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-microg-capability.py"
SPEC = importlib.util.spec_from_file_location("bdfs_microg_capability", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)

def target():
    return {
      "schema_version":"1.0","target_id":"debian12-x86_64",
      "host":{"os":"Debian","release":"12","architecture":"x86_64","form":"container"},
      "runtime":{"kind":"android-container","qualified":True,"android_api_level":35,
                 "exposed_apis":["location","package-manager","service-binding"],"adapter_id":"waydroid-adapter"},
      "required_apis":["location","package-manager"],
      "policy":{"source_pinned":True,"license_reviewed":True,"provenance_verified":True,"security_approved":True}
    }

class CapabilityTests(unittest.TestCase):
    def resolve_data(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"target.json"
            path.write_text(json.dumps(data),encoding="utf-8")
            return MODULE.resolve(MODULE.load_target(path))

    def test_qualified_android_container_is_supported_but_not_executable(self):
        result=self.resolve_data(target())
        self.assertEqual(result["status"],"supported")
        self.assertEqual(result["release_action"],"continue-to-evidence-gated-build")
        self.assertTrue(result["plan_only"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["execution_performed"])
        self.assertEqual(result["qualification"],"declared-only")

    def test_host_without_android_runtime_is_unsupported(self):
        data=target()
        data["runtime"]={"kind":"none","qualified":False,"exposed_apis":[],"adapter_id":None}
        self.assertEqual(self.resolve_data(data)["status"],"unsupported")

    def test_declared_but_unqualified_runtime_requires_adapter_qualification(self):
        data=target()
        data["runtime"]["qualified"]=False
        self.assertEqual(self.resolve_data(data)["status"],"adapter-required")

    def test_missing_api_is_partial_and_stops_microg_path(self):
        data=target()
        data["runtime"]["exposed_apis"]=["location"]
        result=self.resolve_data(data)
        self.assertEqual(result["status"],"partial")
        self.assertEqual(result["missing_apis"],["package-manager"])
        self.assertEqual(result["release_action"],"stop-microg-path")

    def test_failed_policy_gate_blocks_even_qualified_runtime(self):
        data=target()
        data["policy"]["provenance_verified"]=False
        self.assertEqual(self.resolve_data(data)["status"],"blocked")

    def test_non_native_runtime_requires_adapter_id(self):
        data=target()
        data["runtime"]["adapter_id"]=None
        self.assertEqual(self.resolve_data(data)["status"],"adapter-required")

    def test_rejects_duplicate_apis_and_bad_shapes(self):
        data=target()
        data["required_apis"]=["location","location"]
        with self.assertRaises(ValueError):
            self.resolve_data(data)
        data=target()
        data["host"]["architecture"]="mips"
        with self.assertRaises(ValueError):
            self.resolve_data(data)

if __name__ == "__main__":
    unittest.main()
