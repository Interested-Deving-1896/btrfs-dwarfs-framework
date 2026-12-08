"""Contract tests for the BDFS Agnostic Architecture & Hardware profile."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "bdfs-validate-manifests.py"
SPEC = importlib.util.spec_from_file_location("bdfs_validate_manifests", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)
FIXTURE = ROOT / "profiles" / "architecture-hardware" / "example.json"


class ArchitectureHardwareProfileTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def validate(self, profile):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            return MODULE.validate_document(path, "architecture-hardware")

    def test_unknown_independent_subengines_are_valid(self):
        self.assertEqual(self.validate(self.profile), [])

    def test_each_subengine_is_required(self):
        for engine in ("cpu", "gpu", "npu", "tpu"):
            with self.subTest(engine=engine):
                profile = json.loads(json.dumps(self.profile))
                del profile[engine]
                self.assertTrue(self.validate(profile))

    def test_invalid_evidence_state_is_rejected(self):
        profile = json.loads(json.dumps(self.profile))
        profile["tpu"]["state"] = "available"
        self.assertTrue(self.validate(profile))

    def test_detected_device_does_not_imply_qualification(self):
        profile = json.loads(json.dumps(self.profile))
        profile["gpu"] = {
            "state": "detected",
            "devices": [{"identity": "renderD128", "status": "detected"}],
            "capabilities": [],
            "limitations": ["Detection only; driver and workload are not validated."]
        }
        self.assertEqual(self.validate(profile), [])
        self.assertEqual(profile["gpu"]["state"], "detected")
        self.assertEqual(profile["bdfs_qualification"]["system"]["state"], "unknown")

    def test_cpu_and_accelerator_evidence_are_separate(self):
        profile = json.loads(json.dumps(self.profile))
        profile["cpu"]["state"] = "native-runtime-tested"
        self.assertEqual(self.validate(profile), [])
        self.assertEqual(profile["gpu"]["state"], "unknown")
        self.assertEqual(profile["npu"]["state"], "unknown")
        self.assertEqual(profile["tpu"]["state"], "unknown")

    def test_unknown_is_not_coerced_to_unsupported(self):
        self.assertEqual(self.profile["cpu"]["state"], "unknown")
        self.assertEqual(self.profile["gpu"]["state"], "unknown")
        self.assertEqual(self.profile["npu"]["state"], "unknown")
        self.assertEqual(self.profile["tpu"]["state"], "unknown")


if __name__ == "__main__":
    unittest.main()
