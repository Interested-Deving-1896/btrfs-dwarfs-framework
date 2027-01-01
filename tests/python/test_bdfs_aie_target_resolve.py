"""Offline safety tests for BDFS AIE target resolution."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-aie-target-resolve.py"
SPEC = importlib.util.spec_from_file_location("bdfs_aie_target_resolve", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def target():
    return {
        "schema_version": 1, "target_id": "debian-bookworm-amd64",
        "os": {"id": "debian", "version": "12"},
        "architecture": "x86_64", "abi": "gnu",
        "libc": {"name": "glibc", "version": "2.36"},
        "userspace": {"provider": "bdfs", "id": "debian-bookworm", "revision": "a" * 40},
        "execution_mode": "virtual_machine", "required_capabilities": ["btrfs.snapshot"],
        "resources": {"cpu": 2, "memory_mib": 2048, "disk_gib": 20},
        "image_format_preferences": ["qcow2"],
        "provenance": {"source_repository": "owner/repo", "source_commit": "b" * 40,
                       "source_digest": "sha256:" + "c" * 64},
    }


def environment(**overrides):
    item = {
        "environment_id": "debian-bookworm-amd64-v1", "digest": "sha256:" + "d" * 64,
        "verified": True, "available": True,
        "os": {"id": "debian", "version": "12"},
        "architecture": "x86_64", "abi": "gnu",
        "libc": {"name": "glibc", "version": "2.36"},
        "userspace": {"provider": "bdfs", "id": "debian-bookworm", "revision": "a" * 40},
        "execution_modes": ["virtual_machine"], "capabilities": ["btrfs.snapshot", "fuse"],
        "image": {"fingerprint": "sha256:" + "e" * 64, "format": "qcow2"},
    }
    item.update(overrides)
    return item


def catalog(*items):
    return {"schema_version": 1, "environments": list(items)}


class BDFSAIETargetResolutionTests(unittest.TestCase):
    def test_resolves_one_verified_compatible_environment(self):
        result = MODULE.resolve_target(target(), catalog(environment()))
        self.assertEqual(result["decision"], "resolved")
        self.assertFalse(result["side_effects"])
        self.assertEqual(result["environment"]["environment_digest"], "sha256:" + "d" * 64)
        self.assertEqual(result["environment"]["image_fingerprint"], "sha256:" + "e" * 64)

    def test_unverified_environment_is_unavailable(self):
        result = MODULE.resolve_target(target(), catalog(environment(verified=False)))
        self.assertEqual(result["decision"], "unavailable")
        self.assertIsNone(result["target_descriptor"])

    def test_abi_or_userspace_mismatch_is_unavailable(self):
        result = MODULE.resolve_target(target(), catalog(environment(abi="musl")))
        self.assertEqual(result["decision"], "unavailable")

    def test_missing_required_capability_is_unavailable(self):
        result = MODULE.resolve_target(target(), catalog(environment(capabilities=[])))
        self.assertEqual(result["decision"], "unavailable")

    def test_string_capability_and_execution_mode_fields_are_not_treated_as_lists(self):
        for field, value in (("capabilities", "btrfs.snapshot"),
                             ("execution_modes", "virtual_machine")):
            result = MODULE.resolve_target(target(), catalog(environment(**{field: value})))
            self.assertEqual(result["decision"], "unavailable")

    def test_missing_or_mutable_image_identity_is_unavailable(self):
        result = MODULE.resolve_target(target(), catalog(environment(image={"fingerprint": "latest"})))
        self.assertEqual(result["decision"], "unavailable")

    def test_multiple_matches_are_ambiguous_not_arbitrarily_selected(self):
        first = environment()
        second = environment(environment_id="debian-bookworm-amd64-v2",
                             digest="sha256:" + "f" * 64)
        result = MODULE.resolve_target(target(), catalog(first, second))
        self.assertEqual(result["decision"], "ambiguous")
        self.assertIsNone(result["target_descriptor"])

    def test_duplicate_environment_ids_are_rejected(self):
        with self.assertRaisesRegex(MODULE.ResolutionError, "duplicate"):
            MODULE.resolve_target(target(), catalog(environment(), environment()))

    def test_non_string_execution_mode_is_rejected(self):
        request = target()
        request["execution_mode"] = ["virtual_machine"]
        with self.assertRaisesRegex(MODULE.ResolutionError, "execution_mode"):
            MODULE.resolve_target(request, catalog(environment()))

    def test_boolean_schema_version_is_rejected(self):
        request = target()
        request["schema_version"] = True
        with self.assertRaisesRegex(MODULE.ResolutionError, "schema_version"):
            MODULE.resolve_target(request, catalog(environment()))

    def test_boolean_resource_limits_are_rejected(self):
        request = target()
        request["resources"]["cpu"] = True
        with self.assertRaisesRegex(MODULE.ResolutionError, "resources.cpu"):
            MODULE.resolve_target(request, catalog(environment()))


if __name__ == "__main__":
    unittest.main()
