"""Offline unit tests for the BDFS QEMU disk adapter."""
import hashlib
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "bdfs_qemu_adapter", ROOT / "scripts" / "bdfs-qemu-disk-adapter.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class QemuAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "disk.raw"
        self.source.write_bytes(b"immutable test disk bytes")
        self.output = self.root / "disk.vmdk"
        self.info = {"format": "raw", "virtual-size": 4096, "actual-size": 25}

    def tearDown(self):
        self.temp.cleanup()

    def valid_vmdk_info(self, filename=None):
        return {
            "format": "vmdk",
            "format-specific": {"type": "vmdk", "data": {"extents": [{
                "filename": filename or self.output.name,
                "format": "SPARSE", "virtual-size": 4096, "actual-size": 25,
            }]}},
        }

    def runner_for(self, info=None, output_bytes=b"converted disk bytes"):
        info = info or self.info
        calls = []

        def runner(argv, **kwargs):
            calls.append(argv)
            if argv[1] == "--version":
                return subprocess.CompletedProcess(argv, 0, "qemu-img version test\n", "")
            if argv[1] == "info":
                target = Path(argv[-1])
                payload = self.valid_vmdk_info() if target == self.output else dict(info)
                return subprocess.CompletedProcess(argv, 0, json.dumps(payload), "")
            if argv[1] == "convert":
                Path(argv[-1]).write_bytes(output_bytes)
                return subprocess.CompletedProcess(argv, 0, "", "")
            raise AssertionError(argv)
        return runner, calls

    def test_inspect_is_read_only_and_reports_digest(self):
        runner, calls = self.runner_for()
        report = MODULE.inspect_disk(self.source, runner=runner)
        self.assertEqual(report["result"], "inspected")
        self.assertEqual(report["source_sha256"], hashlib.sha256(self.source.read_bytes()).hexdigest())
        self.assertFalse(report["side_effects"])
        self.assertFalse(any(call[1] == "convert" for call in calls))

    def test_convert_requires_explicit_offline_assertion(self):
        runner, _ = self.runner_for()
        with self.assertRaisesRegex(MODULE.AdapterError, "offline immutable copy"):
            MODULE.convert_disk(self.source, self.output, "vmdk",
                                source_is_offline=False, runner=runner)
        self.assertFalse(self.output.exists())

    def test_vmdk_export_records_lineage_and_digest(self):
        runner, calls = self.runner_for()
        report = MODULE.convert_disk(
            self.source, self.output, "vmdk", source_is_offline=True,
            vmdk_subformat="streamOptimized", runner=runner,
        )
        self.assertEqual(report["result"], "converted-and-verified")
        self.assertEqual(report["output"]["format"], "vmdk")
        self.assertEqual(report["lineage"]["parent_sha256"], report["source"]["sha256"])
        self.assertEqual(report["output"]["sha256"], hashlib.sha256(self.output.read_bytes()).hexdigest())
        convert_call = next(call for call in calls if call[1] == "convert")
        self.assertIn("subformat=streamOptimized", convert_call)
        self.assertFalse(report["guest_launched"])
        self.assertFalse(report["incus_imported"])

    def test_refuses_existing_output(self):
        self.output.write_bytes(b"keep")
        runner, _ = self.runner_for()
        with self.assertRaisesRegex(MODULE.AdapterError, "must not already exist"):
            MODULE.convert_disk(self.source, self.output, "vmdk",
                                source_is_offline=True, runner=runner)
        self.assertEqual(self.output.read_bytes(), b"keep")

    def test_refuses_backing_file(self):
        runner, _ = self.runner_for({"format": "qcow2", "backing-filename": "base.qcow2"})
        with self.assertRaisesRegex(MODULE.AdapterError, "backing-file"):
            MODULE.inspect_disk(self.source, runner=runner)

    def test_refuses_internal_snapshots(self):
        runner, _ = self.runner_for({"format": "qcow2", "snapshots": [{"id": "1"}]})
        with self.assertRaisesRegex(MODULE.AdapterError, "snapshots"):
            MODULE.inspect_disk(self.source, runner=runner)

    def test_refuses_encrypted_image(self):
        runner, _ = self.runner_for({"format": "vmdk", "encrypted": True})
        with self.assertRaisesRegex(MODULE.AdapterError, "encrypted"):
            MODULE.inspect_disk(self.source, runner=runner)

    def test_refuses_unknown_format(self):
        runner, _ = self.runner_for({"format": "mystery"})
        with self.assertRaisesRegex(MODULE.AdapterError, "unsupported"):
            MODULE.inspect_disk(self.source, runner=runner)

    def test_refuses_external_vmdk_extent(self):
        runner, _ = self.runner_for({
            "format": "vmdk",
            "format-specific": {"type": "vmdk", "data": {
                "extents": [{"filename": "disk-flat.vmdk", "format": "FLAT", "virtual-size": 4096}]
            }},
        })
        with self.assertRaisesRegex(MODULE.AdapterError, "external VMDK extent"):
            MODULE.inspect_disk(self.source, runner=runner)

    def test_refuses_multi_extent_vmdk(self):
        runner, _ = self.runner_for({
            "format": "vmdk",
            "format-specific": {"type": "vmdk", "data": {
                "extents": [
                    {"filename": self.source.name, "format": "SPARSE"},
                    {"filename": "disk-s002.vmdk", "format": "FLAT"},
                ]
            }},
        })
        with self.assertRaisesRegex(MODULE.AdapterError, "multi-extent"):
            MODULE.inspect_disk(self.source, runner=runner)

    def test_refuses_vmdk_without_format_specific_metadata(self):
        runner, _ = self.runner_for({"format": "vmdk"})
        with self.assertRaisesRegex(MODULE.AdapterError, "metadata is missing"):
            MODULE.inspect_disk(self.source, runner=runner)

    def test_refuses_vmdk_with_missing_or_empty_extent_list(self):
        for data in ({"other": []}, {"extents": []}, {"extents": None}):
            with self.subTest(data=data):
                runner, _ = self.runner_for({
                    "format": "vmdk",
                    "format-specific": {"type": "vmdk", "data": data},
                })
                with self.assertRaisesRegex(MODULE.AdapterError, "extent list"):
                    MODULE.inspect_disk(self.source, runner=runner)

    def test_refuses_vmdk_extent_without_filename_or_format(self):
        for extent in ({"format": "SPARSE"}, {"filename": self.source.name}):
            with self.subTest(extent=extent):
                runner, _ = self.runner_for({
                    "format": "vmdk",
                    "format-specific": {"type": "vmdk", "data": {"extents": [extent]}},
                })
                with self.assertRaises(MODULE.AdapterError):
                    MODULE.inspect_disk(self.source, runner=runner)

    def test_removes_partial_output_after_failed_conversion(self):
        def failing_runner(argv, **kwargs):
            if argv[1] == "--version":
                return subprocess.CompletedProcess(argv, 0, "qemu-img test", "")
            if argv[1] == "info":
                return subprocess.CompletedProcess(argv, 0, json.dumps(self.info), "")
            if argv[1] == "convert":
                Path(argv[-1]).write_bytes(b"partial")
                return subprocess.CompletedProcess(argv, 1, "", "conversion failed")
            raise AssertionError(argv)
        with self.assertRaisesRegex(MODULE.AdapterError, "conversion failed"):
            MODULE.convert_disk(self.source, self.output, "vmdk",
                                source_is_offline=True, runner=failing_runner)
        self.assertFalse(self.output.exists())

    def test_refuses_vmdk_subformat_for_non_vmdk_output(self):
        runner, _ = self.runner_for()
        with self.assertRaisesRegex(MODULE.AdapterError, "only applies"):
            MODULE.convert_disk(self.source, self.output, "qcow2",
                                source_is_offline=True, vmdk_subformat="streamOptimized",
                                runner=runner)

    def test_source_is_not_modified(self):
        before = self.source.read_bytes()
        runner, _ = self.runner_for()
        MODULE.convert_disk(self.source, self.output, "vmdk",
                            source_is_offline=True, runner=runner)
        self.assertEqual(self.source.read_bytes(), before)

    def test_rejects_symlink_source(self):
        link = self.root / "source-link"
        link.symlink_to(self.source)
        with self.assertRaisesRegex(MODULE.AdapterError, "non-symlink"):
            MODULE.inspect_disk(link, runner=self.runner_for()[0])


if __name__ == "__main__":
    unittest.main()
