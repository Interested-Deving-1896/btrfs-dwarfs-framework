"""Offline policy tests for the read-only Incus artifact intake gate."""
import hashlib
import importlib.util
import io
import json
import subprocess
import tarfile
import tempfile
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("incus_intake", ROOT / "scripts" / "validate-incus-artifact-intake.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

REGISTRY = {
    "schema_version": 1,
    "subsystem": {"repository": "Interested-Deving-1896/Incus-Engine-Subsystem"},
    "components": [
        {"id": "linux-toolkit", "repository": "Interested-Deving-1896/incus-linux-toolkit", "platform": "linux"},
        {"id": "waydroid-toolkit", "repository": "Interested-Deving-1896/incus-waydroid-toolkit", "platform": "android"},
        {"id": "macos-toolkit", "repository": "Interested-Deving-1896/Incus-MacOS-Toolkit", "platform": "macos"},
    ],
}
REGISTRY_BYTES = b"fixture registry bytes"
LOCK = {"repository": "Interested-Deving-1896/Incus-Engine-Subsystem",
        "commit": "a" * 40, "sha256": hashlib.sha256(REGISTRY_BYTES).hexdigest()}

def manifest_for(payload):
    return {
        "schemaVersion": "1.0", "artifactId": "incus-linux-rootfs", "kind": "rootfs",
        "createdAt": "2026-12-04T12:00:00Z",
        "source": {"adapter": "incus-engine-subsystem", "reference": "linux-toolkit"},
        "platform": {"os": "linux", "distribution": "ubuntu", "version": "24.04", "architecture": "amd64"},
        "payload": {"format": "tar", "sizeBytes": len(payload),
                    "digest": "sha256:" + hashlib.sha256(payload).hexdigest()},
        "provenance": {"repository": "Interested-Deving-1896/incus-linux-toolkit",
                       "commit": "b" * 40, "license": "Apache-2.0"},
        "security": {"containsSecrets": False, "containsMachineIdentity": False,
                     "hooksPresent": False, "hooksDefaultState": "absent"},
        "capabilities": ["inspect", "import"],
    }

class IntakePolicyTests(unittest.TestCase):
    def validate(self, mutate=None, lock=LOCK):
        payload = b"offline fixture payload"
        manifest = manifest_for(payload)
        if mutate:
            mutate(manifest)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "payload.tar"
            path.write_bytes(payload)
            return MODULE.validate_intake(manifest, REGISTRY, lock, REGISTRY_BYTES, path)

    def test_accepts_pinned_linux_component_and_digest(self):
        self.assertEqual(self.validate(), [])

    def test_rejects_android_component(self):
        errors = self.validate(lambda m: m["source"].update(reference="waydroid-toolkit"))
        self.assertTrue(any("only registry components classified as linux" in e for e in errors))

    def test_rejects_unknown_component(self):
        errors = self.validate(lambda m: m["source"].update(reference="not-registered"))
        self.assertTrue(any("not present in the pinned registry" in e for e in errors))

    def test_rejects_unpinned_source_commit(self):
        errors = self.validate(lambda m: m["provenance"].update(commit="main"))
        self.assertTrue(any("full 40-character" in e for e in errors))

    def test_rejects_registry_digest_mismatch(self):
        lock = dict(LOCK, sha256="0" * 64)
        errors = self.validate(lock=lock)
        self.assertTrue(any("registry file checksum mismatch" in e for e in errors))

    def test_rejects_payload_digest_mismatch(self):
        errors = self.validate(lambda m: m["payload"].update(digest="sha256:" + "0" * 64))
        self.assertTrue(any("checksum mismatch" in e for e in errors))

    def test_rejects_non_linux_platform(self):
        errors = self.validate(lambda m: m["platform"].update(os="windows"))
        self.assertTrue(any("only Linux artifacts" in e for e in errors))

    def test_rejects_hook_execution(self):
        errors = self.validate(lambda m: m.update(capabilities=["run-hooks"]))
        self.assertTrue(any("run-hooks is forbidden" in e for e in errors))

    def test_rejects_secret_bearing_artifact(self):
        errors = self.validate(lambda m: m["security"].update(containsSecrets=True))
        self.assertTrue(any("containsSecrets" in e for e in errors))


    def test_cli_accepts_valid_archive_end_to_end(self):
        import yaml
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            payload_path = root / "rootfs.tar"
            with tarfile.open(payload_path, "w") as archive:
                info = tarfile.TarInfo("etc/os-release")
                data = b'ID=ubuntu\nVERSION_ID="24.04"\n'
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
            payload = payload_path.read_bytes()
            manifest = manifest_for(payload)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            registry_path = root / "components.yml"
            registry_bytes = yaml.safe_dump(REGISTRY, sort_keys=False).encode("utf-8")
            registry_path.write_bytes(registry_bytes)
            lock_path = root / "registry-lock.json"
            lock = dict(LOCK, sha256=hashlib.sha256(registry_bytes).hexdigest())
            lock_path.write_text(json.dumps(lock), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "validate-incus-artifact-intake.py"),
                 str(manifest_path), "--registry", str(registry_path),
                 "--registry-lock", str(lock_path), "--payload", str(payload_path)],
                text=True, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["result"], "eligible-for-separate-intake-review")
            self.assertFalse(report["side_effects"])
            self.assertFalse(report["imported"])
            self.assertFalse(report["deployed"])

if __name__ == "__main__":
    unittest.main()
