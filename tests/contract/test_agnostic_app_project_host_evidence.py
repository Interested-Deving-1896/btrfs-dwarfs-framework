import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "integrations" / "agnostic-app-project"))
from host_evidence import validate_host_evidence


class HostEvidenceContractTests(unittest.TestCase):
    def setUp(self):
        self.report = {
            "schema_version":"1.0","evidence_kind":"test-fixture",
            "host":{"host_id":"fixture-host","architecture":"x86_64","kernel_release":"fixture-kernel","incus_version":"fixture-incus"},
            "captured_at":"2026-12-24T10:00:00Z",
            "incus":{"server_ready":True,"vm_driver":True,"project_isolated":True,"storage_pool_isolated":True,"network_isolated":True},
            "capabilities":{"separate_guest_kernel":True,"hardware_virtualization":True,"resource_limits":True},
            "isolation":{"unprivileged_guest":True,"no_host_devices":True,"no_host_mounts":True,"no_runtime_sockets":True,"no_guest_host_api":True,"egress_denied":True},
            "probe":{"nonce":"fixture-nonce-0123456789","completed":True,"checks":[
                "incus-server-ready","vm-driver-available","guest-kernel-distinct","storage-isolated",
                "network-egress-denied","resource-limits-enforced","no-host-device-mount-socket-exposure"]},
            "trust":{"signature_status":"not-verified","host_identity_status":"not-verified","structural_only":True}
        }

    def test_valid_fixture_never_becomes_build_eligible(self):
        result = validate_host_evidence(self.report)
        self.assertFalse(result["host_identity_verified"])
        self.assertFalse(result["signature_verified"])
        self.assertFalse(result["vm_capability_verified"])
        self.assertFalse(result["build_eligible"])

    def test_rejects_missing_or_failed_controls(self):
        for section, key in (("incus","network_isolated"),("capabilities","hardware_virtualization"),
                             ("isolation","egress_denied")):
            report = copy.deepcopy(self.report)
            report[section][key] = False
            with self.subTest(section=section), self.assertRaises(ValueError):
                validate_host_evidence(report)

    def test_rejects_incomplete_probe_and_forged_trust_status(self):
        report = copy.deepcopy(self.report)
        report["probe"]["checks"].pop()
        with self.assertRaises(ValueError):
            validate_host_evidence(report)
        report = copy.deepcopy(self.report)
        report["trust"]["signature_status"] = "verified"
        with self.assertRaises(ValueError):
            validate_host_evidence(report)

    def test_rejects_unknown_fields_and_timezone_free_timestamps(self):
        report = copy.deepcopy(self.report)
        report["host"]["shell"] = "unexpected"
        with self.assertRaises(ValueError):
            validate_host_evidence(report)
        report = copy.deepcopy(self.report)
        report["captured_at"] = "2026-12-24T10:00:00"
        with self.assertRaises(ValueError):
            validate_host_evidence(report)


if __name__ == "__main__":
    unittest.main()
