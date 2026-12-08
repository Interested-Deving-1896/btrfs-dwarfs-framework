"""Tests for the read-only BDFS AAHE host inventory adapter."""
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "bdfs-aahe-inventory.py"
SPEC = importlib.util.spec_from_file_location("bdfs_aahe_inventory", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)

VALIDATOR_SCRIPT = ROOT / "scripts" / "bdfs-validate-manifests.py"
VALIDATOR_SPEC = importlib.util.spec_from_file_location("bdfs_validate_manifests", VALIDATOR_SCRIPT)
VALIDATOR = importlib.util.module_from_spec(VALIDATOR_SPEC)
assert VALIDATOR_SPEC and VALIDATOR_SPEC.loader
VALIDATOR_SPEC.loader.exec_module(VALIDATOR)


class AaheInventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "proc").mkdir()
        (self.root / "sys/class/drm/card0/device").mkdir(parents=True)
        (self.root / "etc").mkdir()
        (self.root / "proc/cpuinfo").write_text(
            "processor : 0\nmodel name : Fixture CPU\nflags : sse avx\n\n"
            "processor : 1\nmodel name : Fixture CPU\nflags : sse avx\n",
            encoding="utf-8",
        )
        (self.root / "etc/os-release").write_text('PRETTY_NAME="Fixture Linux"\n', encoding="utf-8")
        device = self.root / "sys/class/drm/card0/device"
        (device / "vendor").write_text("0x1234", encoding="utf-8")
        (device / "device").write_text("0xabcd", encoding="utf-8")
        (device / "class").write_text("0x030000", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_cpu_features_are_observations_not_qualification(self):
        profile = MODULE.build_profile(self.root)
        self.assertEqual(profile["cpu"]["state"], "observed")
        ids = {item["id"] for item in profile["cpu"]["capabilities"]}
        self.assertIn("cpu.feature.avx", ids)
        self.assertIn("cpu.logical_processor_count", ids)
        self.assertEqual(profile["bdfs_qualification"]["system"]["state"], "unknown")

    def test_drm_card_is_detected_without_workload_claim(self):
        profile = MODULE.build_profile(self.root)
        self.assertEqual(profile["gpu"]["state"], "detected")
        self.assertEqual(profile["gpu"]["devices"][0]["vendor_id"], "1234")
        self.assertEqual(profile["gpu"]["capabilities"], [])
        self.assertIn("not successful driver operation", profile["gpu"]["limitations"][0])

    def test_render_only_drm_node_is_detected(self):
        shutil.rmtree(self.root / "sys/class/drm/card0")
        render_device = self.root / "sys/class/drm/renderD128"
        (render_device / "device").mkdir(parents=True)
        for name, value in (("vendor", "0x4321"), ("device", "0xdcba"), ("class", "0x030000")):
            (render_device / "device" / name).write_text(value, encoding="utf-8")
        profile = MODULE.build_profile(self.root)
        self.assertEqual(profile["gpu"]["state"], "detected")
        self.assertEqual(len(profile["gpu"]["devices"]), 1)
        self.assertEqual(profile["gpu"]["devices"][0]["identity"], "renderD128")
        self.assertEqual(profile["gpu"]["devices"][0]["vendor_id"], "4321")

    def test_card_and_render_nodes_for_same_device_are_deduplicated(self):
        (self.root / "sys/class/drm/renderD128").symlink_to(
            self.root / "sys/class/drm/card0", target_is_directory=True
        )
        profile = MODULE.build_profile(self.root)
        self.assertEqual(len(profile["gpu"]["devices"]), 1)

    def test_non_drm_pci_display_controller_is_detected(self):
        pci = self.root / "sys/bus/pci/devices/0000:01:00.0"
        pci.mkdir(parents=True)
        for name, value in (("vendor", "0x10de"), ("device", "0x2684"),
                            ("class", "0x030000"), ("revision", "0xa1")):
            (pci / name).write_text(value, encoding="utf-8")
        driver = self.root / "sys/bus/pci/drivers/nouveau"
        driver.mkdir(parents=True)
        (pci / "driver").symlink_to(driver)
        profile = MODULE.build_profile(self.root)
        self.assertEqual(profile["gpu"]["state"], "detected")
        device = next(item for item in profile["gpu"]["devices"]
                      if item["identity"] == "0000:01:00.0")
        self.assertEqual(device["vendor_id"], "10de")
        self.assertEqual(device["device_id"], "2684")
        self.assertEqual(device["driver"], "nouveau")
        self.assertIn("aahe-gpu-sysfs-pci", device["evidence_refs"])
        self.assertEqual(profile["gpu"]["capabilities"], [])

    def test_pci_display_class_is_required_for_non_drm_fallback(self):
        pci = self.root / "sys/bus/pci/devices/0000:02:00.0"
        pci.mkdir(parents=True)
        (pci / "class").write_text("0x120000", encoding="utf-8")
        profile = MODULE.build_profile(self.root)
        self.assertFalse(any(item["identity"] == "0000:02:00.0"
                             for item in profile["gpu"]["devices"]))

    def test_npu_and_tpu_remain_unknown_without_authoritative_adapter(self):
        profile = MODULE.build_profile(self.root)
        self.assertEqual(profile["npu"]["state"], "unknown")
        self.assertEqual(profile["tpu"]["state"], "unknown")
        self.assertEqual(profile["npu"]["devices"], [])
        self.assertEqual(profile["tpu"]["devices"], [])

    def test_generated_profile_passes_schema_and_evidence_validation(self):
        profile = MODULE.build_profile(self.root)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            self.assertEqual(VALIDATOR.validate_document(path, "architecture-hardware"), [])

    def test_unresolved_evidence_reference_is_rejected(self):
        profile = MODULE.build_profile(self.root)
        profile["cpu"]["evidence_refs"] = ["missing-evidence"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            failures = VALIDATOR.validate_document(path, "architecture-hardware")
        self.assertTrue(any("does not resolve" in failure for failure in failures))

    def test_evidence_timestamp_requires_timezone(self):
        profile = MODULE.build_profile(self.root)
        profile["evidence"][0]["observed_at"] = "2026-12-08T10:00:00"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            failures = VALIDATOR.validate_document(path, "architecture-hardware")
        self.assertTrue(any("date-time" in failure for failure in failures))

    def test_duplicate_evidence_ids_are_rejected(self):
        profile = MODULE.build_profile(self.root)
        profile["evidence"].append(dict(profile["evidence"][0]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            failures = VALIDATOR.validate_document(path, "architecture-hardware")
        self.assertTrue(any("duplicate evidence IDs" in failure for failure in failures))

    def test_cpu_topology_and_hypervisor_are_observations(self):
        topology = self.root / "sys/devices/system/cpu"
        for cpu, package, core in (("cpu0", "0", "0"), ("cpu1", "0", "0"), ("cpu2", "0", "1")):
            cpu_topology = topology / cpu / "topology"
            cpu_topology.mkdir(parents=True)
            (cpu_topology / "physical_package_id").write_text(package, encoding="utf-8")
            (cpu_topology / "core_id").write_text(core, encoding="utf-8")
        (self.root / "sys/hypervisor").mkdir(parents=True)
        (self.root / "sys/hypervisor/type").write_text("fixture-hypervisor", encoding="utf-8")
        profile = MODULE.build_profile(self.root)
        values = {item["id"]: item for item in profile["cpu"]["capabilities"]}
        self.assertEqual(values["cpu.topology.online_logical_processors"]["value"], 3)
        self.assertEqual(values["cpu.topology.package_count"]["value"], 1)
        self.assertEqual(values["cpu.topology.core_count"]["value"], 2)
        self.assertEqual(values["cpu.virtualization.hypervisor_type"]["value"], "fixture-hypervisor")
        self.assertEqual(values["cpu.inventory_process_abi"]["scope"], "inventory-process-only")
        self.assertIn("aahe-cpu-sysfs", values["cpu.topology.core_count"]["evidence_refs"])

    def test_numa_node_count_is_read_from_sysfs(self):
        nodes = self.root / "sys/devices/system/node"
        (nodes / "node0").mkdir(parents=True)
        (nodes / "node1").mkdir()
        profile = MODULE.build_profile(self.root)
        values = {item["id"]: item for item in profile["cpu"]["capabilities"]}
        self.assertEqual(values["cpu.topology.numa_node_count"]["value"], 2)
        self.assertEqual(values["cpu.topology.numa_node_count"]["scope"], "kernel-sysfs")
        self.assertEqual(values["cpu.topology.numa_node_count"]["evidence_refs"],
                         ["aahe-cpu-sysfs"])

    def test_missing_numa_sysfs_does_not_infer_single_node(self):
        profile = MODULE.build_profile(self.root)
        ids = {item["id"] for item in profile["cpu"]["capabilities"]}
        self.assertNotIn("cpu.topology.numa_node_count", ids)

    def test_cpu_capability_evidence_references_resolve(self):
        profile = MODULE.build_profile(self.root)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            self.assertEqual(VALIDATOR.validate_document(path, "architecture-hardware"), [])

    def test_missing_cpu_inventory_stays_unknown(self):
        (self.root / "proc/cpuinfo").unlink()
        profile = MODULE.build_profile(self.root)
        self.assertEqual(profile["cpu"]["state"], "unknown")
        self.assertEqual(profile["cpu"]["devices"], [])


    def test_inventory_emits_read_only_provider_declarations(self):
        profile = MODULE.build_profile(self.root)
        providers = {item["provider_id"]: item for item in profile["provider_adapters"]}
        self.assertIn("linux.procfs.cpu", providers)
        self.assertIn("linux.sysfs.drm", providers)
        self.assertEqual(providers["linux.procfs.cpu"]["access"], "read-only")
        self.assertEqual(providers["linux.procfs.cpu"]["authority"], "procfs")
        self.assertEqual(providers["linux.sysfs.pci-display"]["domain"], "gpu")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            self.assertEqual(VALIDATOR.validate_document(path, "architecture-hardware"), [])

    def test_read_only_provider_contract_and_evidence_reference_validate(self):
        profile = MODULE.build_profile(self.root)
        profile["provider_adapters"] = [{
            "provider_id": "linux.sysfs.gpu",
            "domain": "gpu",
            "interface": "sysfs DRM and PCI display class",
            "interface_version": "linux-sysfs-v1",
            "authority": "sysfs",
            "execution": "in-process",
            "access": "read-only",
            "enabled": True,
            "evidence_refs": ["aahe-gpu-sysfs-drm", "aahe-gpu-sysfs-pci"],
            "limitations": ["Detection only; no driver or workload qualification."]
        }]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            self.assertEqual(VALIDATOR.validate_document(path, "architecture-hardware"), [])

    def test_duplicate_provider_ids_are_rejected(self):
        profile = MODULE.build_profile(self.root)
        adapter = {
            "provider_id": "linux.procfs.cpu",
            "domain": "cpu",
            "interface": "/proc/cpuinfo",
            "interface_version": "linux-procfs-v1",
            "authority": "procfs",
            "execution": "in-process",
            "access": "read-only",
            "evidence_refs": ["aahe-cpu-procfs"]
        }
        profile["provider_adapters"] = [adapter, dict(adapter)]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            failures = VALIDATOR.validate_document(path, "architecture-hardware")
        self.assertTrue(any("duplicate provider ID" in failure for failure in failures))

    def test_provider_contract_rejects_unresolved_evidence(self):
        profile = MODULE.build_profile(self.root)
        profile["provider_adapters"] = [{
            "provider_id": "vendor.npu",
            "domain": "npu",
            "interface": "vendor runtime metadata",
            "interface_version": "1",
            "authority": "runtime-api",
            "execution": "service",
            "access": "read-only",
            "evidence_refs": ["missing-evidence"]
        }]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            failures = VALIDATOR.validate_document(path, "architecture-hardware")
        self.assertTrue(any("does not resolve" in failure for failure in failures))


if __name__ == "__main__":
    unittest.main()
