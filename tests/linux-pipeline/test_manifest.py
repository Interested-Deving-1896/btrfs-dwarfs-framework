#!/usr/bin/env python3
"""Unit tests for the read-only Linux pipeline manifest planner."""
import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("linux_pipeline", ROOT / "scripts/linux-pipeline.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def valid_manifest():
    return {
        "schema_version": 1,
        "pipeline": {
            "id": "test-debian",
            "target": {
                "os_family": "linux", "distribution": "debian",
                "release": "stable", "architecture": "amd64",
                "userspace": {"libc": "glibc", "init_system": "systemd", "package_manager": "apt"}
            },
            "host": {"os_family": "linux", "architecture": "amd64"},
            "stages": {"userspace": True, "kernel": False, "rootfs_assembly": False,
                       "boot_image_assembly": False, "cross_compile": False},
            "inputs": {"source_revision": "0123456789abcdef0123456789abcdef01234567",
                       "toolchain": "debian-build-essential", "package_snapshot": "debian-snapshot-2026-01"},
            "output": {"format": "rootfs-tar", "directory": "artifacts/test"},
            "safety": {"mode": "plan-only", "allow_host_writes": False,
                       "allow_device_writes": False, "allow_install": False,
                       "allow_deploy": False, "allow_signing": False, "allow_publish": False}
        }
    }


class ManifestTests(unittest.TestCase):
    def test_valid_manifest(self):
        self.assertEqual(MODULE.validate_manifest(valid_manifest())["id"], "test-debian")

    def test_rejects_mutable_source_reference(self):
        data = valid_manifest()
        data["pipeline"]["inputs"]["source_revision"] = "main"
        with self.assertRaises(MODULE.ManifestError):
            MODULE.validate_manifest(data)

    def test_rejects_host_writes(self):
        data = valid_manifest()
        data["pipeline"]["safety"]["allow_host_writes"] = True
        with self.assertRaises(MODULE.ManifestError):
            MODULE.validate_manifest(data)

    def test_rejects_boot_image_without_kernel(self):
        data = valid_manifest()
        data["pipeline"]["stages"]["boot_image_assembly"] = True
        with self.assertRaises(MODULE.ManifestError):
            MODULE.validate_manifest(data)

    def test_rejects_implicit_cross_compile(self):
        data = valid_manifest()
        data["pipeline"]["stages"]["cross_compile"] = True
        with self.assertRaises(MODULE.ManifestError):
            MODULE.validate_manifest(data)

    def test_rejects_bionic_as_glibc_alias(self):
        data = valid_manifest()
        data["pipeline"]["target"]["userspace"]["libc"] = "android"
        with self.assertRaises(MODULE.ManifestError):
            MODULE.validate_manifest(data)

    def test_rejects_path_traversal(self):
        data = valid_manifest()
        data["pipeline"]["output"]["directory"] = "artifacts/../../etc"
        with self.assertRaises(MODULE.ManifestError):
            MODULE.validate_manifest(data)

    def test_plan_is_explicitly_non_executing(self):
        output = MODULE.plan(MODULE.validate_manifest(valid_manifest()))
        self.assertIn("NOT IMPLEMENTED", output)
        self.assertIn("read-only", output)


if __name__ == "__main__":
    unittest.main()
