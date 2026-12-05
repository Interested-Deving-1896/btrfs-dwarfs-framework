"""Tests for BDFS VM disk manifest generation."""
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "bdfs_qemu_manifest", ROOT / "scripts" / "create-bdfs-vm-disk-manifest.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ManifestBuilderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.payload = self.root / "disk.vmdk"
        self.payload.write_bytes(b"verified disk payload")
        digest = hashlib.sha256(self.payload.read_bytes()).hexdigest()
        self.report = {
            "result": "converted-and-verified",
            "source": {"sha256": "a" * 64},
            "output": {
                "format": "vmdk", "sha256": digest,
                "size_bytes": self.payload.stat().st_size,
                "qemu_info": {"format": "vmdk"},
            },
            "adapter": {"id": "bdfs-qemu-img", "version": "qemu-img test"},
            "warnings": ["test warning"],
            "incus_imported": False, "guest_launched": False,
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_builds_valid_vmdk_vm_image_manifest(self):
        manifest = MODULE.build_manifest(self.report, self.payload)
        schema = MODULE.load_json(MODULE.SCHEMA_PATH)
        self.assertEqual(
            list(MODULE.Draft202012Validator(schema).iter_errors(manifest)), []
        )
        self.assertEqual(manifest["kind"], "vm-image")
        self.assertEqual(manifest["payload"]["format"], "vmdk")
        self.assertEqual(manifest["annotations"]["bootability"], "unqualified")
        self.assertEqual(manifest["annotations"]["securityReview"], "required")
        self.assertTrue(manifest["conversion"]["lossy"])

    def test_rejects_payload_digest_mismatch(self):
        self.report["output"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(MODULE.ManifestError, "do not match"):
            MODULE.build_manifest(self.report, self.payload)

    def test_rejects_payload_size_mismatch(self):
        self.report["output"]["size_bytes"] += 1
        with self.assertRaisesRegex(MODULE.ManifestError, "do not match"):
            MODULE.build_manifest(self.report, self.payload)

    def test_rejects_unqualified_report(self):
        self.report["result"] = "inspected"
        with self.assertRaisesRegex(MODULE.ManifestError, "converted-and-verified"):
            MODULE.build_manifest(self.report, self.payload)

    def test_rejects_format_mismatch(self):
        self.report["output"]["qemu_info"]["format"] = "qcow2"
        with self.assertRaisesRegex(MODULE.ManifestError, "matching qemu-img"):
            MODULE.build_manifest(self.report, self.payload)

    def test_rejects_unexpected_incus_side_effect(self):
        self.report["guest_launched"] = True
        with self.assertRaisesRegex(MODULE.ManifestError, "unexpected Incus"):
            MODULE.build_manifest(self.report, self.payload)


if __name__ == "__main__":
    unittest.main()
