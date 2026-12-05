#!/usr/bin/env python3
"""Offline schema tests for BDFS Incus artifact interoperability."""
import json
import unittest
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_SCHEMA = ROOT / "doc/schemas/bdfs-incus-interoperability-artifact.schema.json"
CAPABILITY_SCHEMA = ROOT / "doc/schemas/bdfs-incus-adapter-capabilities.schema.json"


def load_schema(path):
    with path.open(encoding="utf-8") as stream:
        schema = json.load(stream)
    Draft202012Validator.check_schema(schema)
    return schema


def artifact(artifact_class, payload_format, **extra):
    value = {
        "schemaVersion": "1.0",
        "artifactId": "fixture:one",
        "artifactClass": artifact_class,
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "source": {"adapter": "fixture"},
        "platform": {"os": "linux", "architecture": "x86_64"},
        "payload": {
            "format": payload_format,
            "sizeBytes": 1,
            "digest": "sha256:" + "a" * 64
        },
        "provenance": {
            "adapter": "fixture",
            "sourceRevision": "1" * 40
        }
    }
    value.update(extra)
    return value


class IncusInteroperabilitySchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.artifact_validator = Draft202012Validator(load_schema(ARTIFACT_SCHEMA))
        cls.capability_validator = Draft202012Validator(load_schema(CAPABILITY_SCHEMA))

    def assert_valid_artifact(self, value):
        self.assertEqual([], list(self.artifact_validator.iter_errors(value)))

    def assert_invalid_artifact(self, value):
        self.assertTrue(list(self.artifact_validator.iter_errors(value)))

    def test_container_rootfs_is_valid_container_artifact(self):
        self.assert_valid_artifact(artifact("incus-container", "rootfs-tar"))

    def test_vm_requires_explicit_bootable_disk(self):
        value = artifact("incus-vm", "qcow2", boot={"bootable": True, "firmware": "uefi"})
        self.assert_valid_artifact(value)

    def test_vm_without_boot_metadata_is_rejected(self):
        self.assert_invalid_artifact(artifact("incus-vm", "qcow2"))

    def test_vm_declared_non_bootable_is_rejected(self):
        self.assert_invalid_artifact(artifact("incus-vm", "qcow2", boot={"bootable": False}))

    def test_container_rootfs_cannot_be_mislabeled_as_vm_disk(self):
        self.assert_invalid_artifact(artifact("incus-vm", "rootfs-tar", boot={"bootable": True}))

    def test_vmdk_is_accepted_as_a_bootable_vm_disk(self):
        self.assert_valid_artifact(artifact("incus-vm", "vmdk", boot={"bootable": True, "firmware": "uefi"}))

    def test_vmdk_cannot_be_mislabeled_as_a_container_rootfs(self):
        self.assert_invalid_artifact(artifact("incus-container", "vmdk"))

    def test_oci_class_accepts_oci_layout(self):
        self.assert_valid_artifact(artifact("oci-container", "oci-layout"))

    def test_oci_class_rejects_qemu_disk(self):
        self.assert_invalid_artifact(artifact("oci-container", "qcow2"))

    def test_bdfs_archive_requires_dwarfs(self):
        self.assert_valid_artifact(artifact("bdfs-archive", "dwarfs"))
        self.assert_invalid_artifact(artifact("bdfs-archive", "qcow2"))

    def test_capability_directions_are_explicit(self):
        value = {
            "schemaVersion": "1.0",
            "adapterId": "qemu-img",
            "adapterVersion": "9.2",
            "operations": [
                {"direction": "inspect", "artifactClass": "incus-vm", "format": "qcow2", "available": True, "lossy": False},
                {"direction": "convert", "artifactClass": "incus-vm", "format": "raw", "inputFormat": "qcow2", "outputFormat": "raw", "available": True, "lossy": False}
            ]
        }
        self.assertEqual([], list(self.capability_validator.iter_errors(value)))

    def test_vmdk_import_and_export_are_independently_declared(self):
        value = {
            "schemaVersion": "1.0",
            "adapterId": "qemu-img-vmdk",
            "adapterVersion": "9.2",
            "operations": [
                {"direction": "import", "artifactClass": "incus-vm", "format": "vmdk", "available": True, "lossy": False},
                {"direction": "export", "artifactClass": "incus-vm", "format": "vmdk", "available": True, "lossy": False}
            ]
        }
        self.assertEqual([], list(self.capability_validator.iter_errors(value)))

    def test_conversion_capability_requires_both_formats(self):
        value = {
            "schemaVersion": "1.0",
            "adapterId": "qemu-img",
            "adapterVersion": "9.2",
            "operations": [
                {"direction": "convert", "artifactClass": "incus-vm", "format": "vmdk", "available": True, "lossy": False}
            ]
        }
        self.assertTrue(list(self.capability_validator.iter_errors(value)))

    def test_capability_schema_rejects_unknown_direction(self):
        value = {
            "schemaVersion": "1.0",
            "adapterId": "fixture",
            "adapterVersion": "1",
            "operations": [
                {"direction": "launch", "artifactClass": "incus-vm", "format": "qcow2", "available": True, "lossy": False}
            ]
        }
        self.assertTrue(list(self.capability_validator.iter_errors(value)))


if __name__ == "__main__":
    unittest.main()
