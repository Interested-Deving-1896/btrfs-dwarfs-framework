"""Tests for the local BDFS archival provenance manifest generator."""
import hashlib
import importlib.util
import json
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "integrations" / "internet-archive" / "bdfs-archive-manifest.py"
SPEC = importlib.util.spec_from_file_location("bdfs_archive_manifest", SCRIPT)
MANIFEST = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MANIFEST)


class ArchiveManifestTests(unittest.TestCase):
    def test_manifest_records_size_digest_and_nonpublication_state(self):
        with tempfile.TemporaryDirectory() as directory:
            artifact = pathlib.Path(directory) / "rootfs.dwarfs"
            payload = b"BDFS archive fixture\x00\x01"
            artifact.write_bytes(payload)
            result = MANIFEST.build_manifest(
                artifact, "snapshot-42", "abc123", "2026-12-09T00:00:00+00:00"
            )
        self.assertEqual(result["artifact"]["size_bytes"], len(payload))
        self.assertEqual(result["artifact"]["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(result["source"]["snapshot_id"], "snapshot-42")
        self.assertEqual(result["source"]["revision"], "abc123")
        self.assertFalse(result["verification"]["remote_upload_performed"])
        self.assertFalse(result["verification"]["remote_retrieval_verified"])

    def test_empty_snapshot_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            artifact = pathlib.Path(directory) / "artifact"
            artifact.write_bytes(b"x")
            with self.assertRaisesRegex(ValueError, "snapshot_id"):
                MANIFEST.build_manifest(artifact, " ")

    def test_missing_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "cannot access"):
                MANIFEST.describe_artifact(pathlib.Path(directory) / "missing")

    def test_directories_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "regular file"):
                MANIFEST.describe_artifact(pathlib.Path(directory))

    def test_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            target = pathlib.Path(directory) / "target"
            link = pathlib.Path(directory) / "link"
            target.write_bytes(b"payload")
            link.symlink_to(target)
            with self.assertRaisesRegex(ValueError, "symbolic link"):
                MANIFEST.describe_artifact(link)

    def test_cli_writes_json_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            artifact = pathlib.Path(directory) / "image.dwarfs"
            output = pathlib.Path(directory) / "manifest.json"
            artifact.write_bytes(b"image")
            self.assertEqual(
                MANIFEST.main([str(artifact), "--snapshot-id", "snap-1", "--output", str(output)]),
                0,
            )
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["artifact"]["name"], "image.dwarfs")


if __name__ == "__main__":
    unittest.main()
