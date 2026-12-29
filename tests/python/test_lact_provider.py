"""Offline contract tests for the LACT-to-AAHE read-only adapter."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "bdfs-lact-provider.py"
SPEC = importlib.util.spec_from_file_location("bdfs_lact_provider", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)
STAMP = "2026-12-29T12:00:00Z"


class LactProviderTests(unittest.TestCase):
    def test_amd_nvidia_intel_identity_and_details_are_normalized(self):
        devices = [
            {"id": "1002:abcd-0000:0001-0000:01:00.0", "name": "AMD Example"},
            {"id": "10de:1234-0000:0002-0000:02:00.0", "name": "NVIDIA Example"},
            {"id": "8086:5678-0000:0003-0000:03:00.0", "name": "Intel Example"},
        ]
        source = {
            "list_devices": {"status": "ok", "data": devices},
            "device_info": {
                devices[0]["id"]: {"status": "ok", "data": {"driver": "amdgpu", "vram_size": 8192}},
                devices[1]["id"]: {"status": "ok", "data": {"driver": "nvidia", "vram_size": 16384}},
                devices[2]["id"]: {"status": "ok", "data": {"driver": "i915", "vram_size": 1024}},
            },
        }
        result = MODULE.normalize(source, STAMP)
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["observations"]), 3)
        self.assertEqual(
            [item["value"]["driver"] for item in result["observations"]],
            ["amdgpu", "nvidia", "i915"],
        )
        self.assertTrue(all(item["state"] == "detected" for item in result["observations"]))

    def test_daemon_absent_or_error_is_unavailable_not_no_gpu(self):
        result = MODULE.normalize({"list_devices": {"status": "error", "data": "unavailable"}}, STAMP)
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["observations"], [])

    def test_no_gpu_is_successful_empty_gpu_lane(self):
        result = MODULE.normalize({"list_devices": {"status": "ok", "data": []}}, STAMP)
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["observations"], [])
        self.assertTrue(any("CPU/NPU/TPU" in item for item in result["limitations"]))

    def test_missing_device_details_are_partial(self):
        result = MODULE.normalize(
            {"list_devices": {"status": "ok", "data": [{"id": "gpu-0", "name": "GPU"}]}},
            STAMP,
        )
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["observations"][0]["state"], "detected")

    def test_unsupported_control_fields_are_never_copied(self):
        source = {
            "list_devices": {"status": "ok", "data": [{"id": "gpu-0"}]},
            "device_info": {"gpu-0": {"status": "ok", "data": {
                "driver": "amdgpu",
                "power_cap": 250,
                "fan_control_enabled": True,
                "overdrive": True,
            }}},
        }
        result = MODULE.normalize(source, STAMP)
        rendered = str(result)
        self.assertNotIn("power_cap", rendered)
        self.assertNotIn("fan_control", rendered)
        self.assertNotIn("overdrive", rendered)

    def test_malformed_response_and_timestamp_fail_closed(self):
        with self.assertRaises(ValueError):
            MODULE.normalize({"list_devices": {"status": "ok", "data": "not-a-list"}}, STAMP)
        with self.assertRaises(ValueError):
            MODULE.normalize({"list_devices": {"status": "ok", "data": []}}, "2026-12-29T12:00:00")

    def test_unknown_device_detail_fields_are_not_promoted(self):
        source = {
            "list_devices": {"status": "ok", "data": [{"id": "gpu-0"}]},
            "device_info": {"gpu-0": {"status": "ok", "data": {
                "driver": "unknown-driver",
                "arbitrary_command": "must-not-escape",
            }}},
        }
        result = MODULE.normalize(source, STAMP)
        self.assertNotIn("arbitrary_command", str(result))


if __name__ == "__main__":
    unittest.main()
