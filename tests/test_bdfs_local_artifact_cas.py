"""Tests for the explicit local BDFS content-addressed store."""
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "bdfs_local_cas", ROOT / "scripts" / "commit-bdfs-artifact.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LocalCasTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.payload = self.root / "disk.vmdk"
        self.payload.write_bytes(b"verified disk bytes")
        self.digest = hashlib.sha256(self.payload.read_bytes()).hexdigest()
        self.manifest = {
            "schemaVersion": "1.0",
            "artifactId": f"bdfs-vm-disk-{self.digest}",
            "kind": "vm-image",
            "createdAt": "2026-12-05T00:00:00Z",
            "source": {"adapter": "bdfs-qemu-img"},
            "payload": {
                "format": "vmdk", "sizeBytes": self.payload.stat().st_size,
                "digest": f"sha256:{self.digest}",
            },
            "capabilities": ["inspect", "export"],
        }
        self.schema = MODULE.load_json(MODULE.SCHEMA_PATH)
        self.store = self.root / "store"

    def tearDown(self):
        self.temp.cleanup()

    def test_commits_content_and_manifest(self):
        result = MODULE.commit_artifact(self.manifest, self.payload, self.store, self.schema)
        self.assertEqual(result["result"], "committed")
        object_path = self.store / result["object"]
        self.assertEqual(object_path.read_bytes(), self.payload.read_bytes())
        committed = json.loads(Path(result["manifest"]).read_text())
        self.assertEqual(committed["payload"]["uri"], result["object"])
        self.assertEqual(committed["annotations"]["storageBackend"], "bdfs-local-cas")
        self.assertEqual(committed["annotations"]["storageCommit"], "committed")
        self.assertEqual(object_path.stat().st_mode & 0o777, 0o444)

    def test_repeated_commit_is_idempotent(self):
        first = MODULE.commit_artifact(self.manifest, self.payload, self.store, self.schema)
        second = MODULE.commit_artifact(self.manifest, self.payload, self.store, self.schema)
        self.assertEqual(first["result"], "committed")
        self.assertEqual(second["result"], "already-committed")

    def test_rejects_digest_mismatch(self):
        bad = json.loads(json.dumps(self.manifest))
        bad["payload"]["digest"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(MODULE.StoreError, "do not match"):
            MODULE.commit_artifact(bad, self.payload, self.store, self.schema)

    def test_rejects_size_mismatch(self):
        bad = json.loads(json.dumps(self.manifest))
        bad["payload"]["sizeBytes"] += 1
        with self.assertRaisesRegex(MODULE.StoreError, "do not match"):
            MODULE.commit_artifact(bad, self.payload, self.store, self.schema)

    def test_rejects_symlink_payload(self):
        link = self.root / "link"
        link.symlink_to(self.payload)
        with self.assertRaisesRegex(MODULE.StoreError, "symlink"):
            MODULE.commit_artifact(self.manifest, link, self.store, self.schema)

    def test_rejects_symlink_store_root(self):
        real = self.root / "real-store"
        real.mkdir()
        link = self.root / "store-link"
        link.symlink_to(real, target_is_directory=True)
        with self.assertRaisesRegex(MODULE.StoreError, "symlink"):
            MODULE.commit_artifact(self.manifest, self.payload, link, self.schema)

    def test_rejects_artifact_id_path_traversal(self):
        bad = json.loads(json.dumps(self.manifest))
        bad["artifactId"] = "../outside"
        with self.assertRaisesRegex(MODULE.StoreError, "artifactId"):
            MODULE.commit_artifact(bad, self.payload, self.store, self.schema)

    def test_rejects_conflicting_artifact_id(self):
        MODULE.commit_artifact(self.manifest, self.payload, self.store, self.schema)
        bad = json.loads(json.dumps(self.manifest))
        bad["payload"]["format"] = "qcow2"
        with self.assertRaisesRegex(MODULE.StoreError, "different manifest"):
            MODULE.commit_artifact(bad, self.payload, self.store, self.schema)

    def test_existing_corrupt_object_is_rejected(self):
        result = MODULE.commit_artifact(self.manifest, self.payload, self.store, self.schema)
        object_path = self.store / result["object"]
        object_path.chmod(0o644)
        object_path.write_bytes(b"tampered")
        with self.assertRaisesRegex(MODULE.StoreError, "integrity verification"):
            MODULE.commit_artifact(self.manifest, self.payload, self.store, self.schema)


if __name__ == "__main__":
    unittest.main()
