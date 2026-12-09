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
        profile["evidence"].append({
            "id": "cpu-native",
            "kind": "native-hardware",
            "method": "CPU runtime smoke test",
            "result": "pass",
            "observed_at": "2026-12-08T12:00:00Z",
            "environment": "native-host",
            "host_fingerprint": "host-sha256:example"
        })
        profile["cpu"]["state"] = "native-runtime-tested"
        profile["cpu"]["evidence_refs"] = ["cpu-native"]
        self.assertEqual(self.validate(profile), [])
        self.assertEqual(profile["gpu"]["state"], "unknown")
        self.assertEqual(profile["npu"]["state"], "unknown")
        self.assertEqual(profile["tpu"]["state"], "unknown")

    def test_native_runtime_claim_requires_passing_native_evidence(self):
        profile = json.loads(json.dumps(self.profile))
        profile["cpu"]["state"] = "native-runtime-tested"
        self.assertTrue(any("requires evidence references" in item
                            for item in self.validate(profile)))

    def test_native_runtime_claim_rejects_static_inspection_evidence(self):
        profile = json.loads(json.dumps(self.profile))
        profile["evidence"].append({
            "id": "cpu-static",
            "kind": "static-inspection",
            "method": "inspect CPU flags",
            "result": "pass",
            "observed_at": "2026-12-08T12:00:00Z",
            "environment": "host-procfs"
        })
        profile["cpu"]["state"] = "native-runtime-tested"
        profile["cpu"]["evidence_refs"] = ["cpu-static"]
        self.assertTrue(any("requires passing evidence" in item
                            for item in self.validate(profile)))

    def test_verified_supported_requires_host_fingerprint(self):
        profile = json.loads(json.dumps(self.profile))
        profile["evidence"].append({
            "id": "cpu-native",
            "kind": "native-hardware",
            "method": "native qualification test",
            "result": "pass",
            "observed_at": "2026-12-08T12:00:00Z",
            "environment": "native-host"
        })
        profile["cpu"]["state"] = "verified-supported"
        profile["cpu"]["evidence_refs"] = ["cpu-native"]
        self.assertTrue(any("host_fingerprint" in item
                            for item in self.validate(profile)))

    def test_driver_validation_requires_driver_identity(self):
        profile = json.loads(json.dumps(self.profile))
        profile["evidence"].append({
            "id": "gpu-driver",
            "kind": "native-hardware",
            "method": "driver validation suite",
            "result": "pass",
            "observed_at": "2026-12-08T12:00:00Z",
            "environment": "native-host"
        })
        profile["gpu"]["state"] = "driver-validated"
        profile["gpu"]["evidence_refs"] = ["gpu-driver"]
        self.assertTrue(any("driver version" in item
                            for item in self.validate(profile)))

    def test_cross_build_claim_requires_cross_compiled_evidence(self):
        profile = json.loads(json.dumps(self.profile))
        profile["evidence"].append({
            "id": "cpu-cross",
            "kind": "cross-compiled",
            "method": "cross-build target validation",
            "result": "pass",
            "observed_at": "2026-12-08T12:00:00Z",
            "environment": "cross-build-runner",
            "toolchain": "example-toolchain"
        })
        profile["cpu"]["state"] = "cross-build-validated"
        profile["cpu"]["evidence_refs"] = ["cpu-cross"]
        self.assertEqual(self.validate(profile), [])

    def test_workload_claim_requires_device_and_runtime_provenance(self):
        profile = json.loads(json.dumps(self.profile))
        profile["evidence"].append({
            "id": "gpu-workload",
            "kind": "native-hardware",
            "method": "GPU workload validation",
            "result": "pass",
            "observed_at": "2026-12-08T12:00:00Z",
            "environment": "native-host"
        })
        profile["gpu"]["state"] = "workload-validated"
        profile["gpu"]["evidence_refs"] = ["gpu-workload"]
        self.assertTrue(any("device_fingerprint and runtime" in item
                            for item in self.validate(profile)))

    def test_bdfs_qualification_uses_same_evidence_gate(self):
        profile = json.loads(json.dumps(self.profile))
        profile["bdfs_qualification"]["kernel"] = {
            "state": "native-runtime-tested",
            "evidence_refs": []
        }
        self.assertTrue(any("bdfs_qualification/kernel/state" in item
                            for item in self.validate(profile)))

    def test_unknown_is_not_coerced_to_unsupported(self):
        self.assertEqual(self.profile["cpu"]["state"], "unknown")
        self.assertEqual(self.profile["gpu"]["state"], "unknown")
        self.assertEqual(self.profile["npu"]["state"], "unknown")
        self.assertEqual(self.profile["tpu"]["state"], "unknown")


if __name__ == "__main__":
    unittest.main()
