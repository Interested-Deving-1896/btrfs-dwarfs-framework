"""Tests for the read-only ASCE capability planner."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-asce-plan.py"
SPEC = importlib.util.spec_from_file_location("bdfs_asce_plan", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def target():
    return {
        "schema_version": "1.0",
        "target_id": "bdfs-lab-x86_64",
        "host": {"os": "Debian", "release": "13", "architecture": "x86_64", "form": "workspace", "runtime": "native"},
        "providers": [
            {"provider_id": "meshtastic", "adapter_id": "mesh-adapter", "adapter_version": "1.0",
             "source": {"repository": "https://github.com/meshtastic/python", "commit": "a" * 40},
             "declared_capabilities": ["mesh-messaging"], "qualification": "qualified", "evidence_refs": ["ci://mesh/acceptance"]},
            {"provider_id": "zerotier", "adapter_id": "zt-adapter", "adapter_version": "1.0",
             "source": {"repository": "https://github.com/zerotier/ZeroTierOne", "commit": "b" * 40},
             "declared_capabilities": ["overlay-connectivity"], "qualification": "qualified", "evidence_refs": ["ci://zt/acceptance"]},
        ],
        "required_capabilities": ["mesh-messaging", "overlay-connectivity"],
        "policy": {"authorization_approved": True, "source_pinned": True, "license_reviewed": True,
                   "provenance_verified": True, "security_reviewed": True, "secrets_externalized": True,
                   "bridging_enabled": False},
    }


class AscePlanTests(unittest.TestCase):
    def test_qualified_declarations_resolve_supported_but_never_execute(self):
        result = MODULE.resolve(target())
        self.assertEqual(result["status"], "supported")
        self.assertTrue(result["plan_only"])
        self.assertFalse(result["executable"])
        self.assertFalse(result["network_access_performed"])
        self.assertFalse(result["radio_transmission_performed"])
        self.assertFalse(result["message_sent"])

    def test_missing_capability_requires_adapter(self):
        data = target()
        data["providers"][0]["qualification"] = "declared"
        self.assertEqual(MODULE.resolve(data)["status"], "adapter-required")

    def test_policy_failure_blocks(self):
        data = target()
        data["policy"]["license_reviewed"] = False
        self.assertEqual(MODULE.resolve(data)["status"], "blocked")

    def test_bridge_is_not_implicitly_qualified(self):
        data = target()
        data["policy"]["bridging_enabled"] = True
        self.assertEqual(MODULE.resolve(data)["status"], "partial")

    def test_unpinned_source_rejected(self):
        data = target()
        data["providers"][0]["source"]["commit"] = "main"
        with self.assertRaises(ValueError):
            MODULE.resolve(data)

    def test_qualified_provider_requires_evidence(self):
        data = target()
        data["providers"][0]["evidence_refs"] = []
        with self.assertRaises(ValueError):
            MODULE.resolve(data)

    def test_duplicate_provider_rejected(self):
        data = target()
        data["providers"].append(data["providers"][0])
        with self.assertRaises(ValueError):
            MODULE.resolve(data)


if __name__ == "__main__":
    unittest.main()
