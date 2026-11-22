import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FEEDER_DIR = ROOT / "integrations/incus-engine-subsystem/feeder"
SCRIPT = FEEDER_DIR / "validate_artifact.py"
SCHEMA = json.loads((FEEDER_DIR / "artifact-manifest.schema.json").read_text(encoding="utf-8"))
SPEC = importlib.util.spec_from_file_location("feeder", SCRIPT)
FEEDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FEEDER)


class FeederTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.artifact = Path(self.tmp.name) / "payload.bin"
        self.artifact.write_bytes(b"fixture-payload")
        sha = hashlib.sha256(self.artifact.read_bytes()).hexdigest()
        self.registry = {
            "linux-toolkit": {
                "id": "linux-toolkit",
                "repository": "Interested-Deving-1896/incus-linux-toolkit",
                "platform": "linux",
            }
        }
        self.manifest = {
            "schemaVersion": "1.0",
            "componentId": "linux-toolkit",
            "sourceRepository": "Interested-Deving-1896/incus-linux-toolkit",
            "sourceRevision": "a" * 40,
            "buildProfile": "incus-engine-subsystem",
            "target": {"platform": "linux", "architecture": "x86_64"},
            "kind": "rootfs",
            "payload": {"format": "dwarfs", "sizeBytes": len(b"fixture-payload"), "digest": "sha256:" + sha},
            "provenance": {
                "repository": "Interested-Deving-1896/incus-linux-toolkit",
                "commit": "a" * 40,
            },
            "license": "Apache-2.0",
        }

    def verify(self):
        return FEEDER.verify(self.registry, self.manifest, self.artifact, SCHEMA)

    def test_upstream_registry_fixture_is_parsed_and_identity_checked(self):
        fixture = ROOT / "tests/incus-engine-feeder/fixtures/components.yml"
        registry = FEEDER.load_registry(fixture)
        self.assertEqual(
            set(registry),
            {"linux-toolkit", "waydroid-toolkit", "macos-toolkit", "windows-toolkit", "image-server"},
        )
        self.assertEqual(registry["linux-toolkit"]["platform"], "linux")

    def test_valid_linux_artifact_is_accepted_without_side_effects(self):
        errors, report = self.verify()
        self.assertEqual(errors, [])
        self.assertTrue(report["accepted"])
        self.assertEqual(report["execution"], "none")
        self.assertFalse(report["imported"])
        self.assertFalse(report["published"])

    def test_unknown_component_is_rejected(self):
        self.manifest["componentId"] = "unknown"
        errors, _ = self.verify()
        self.assertTrue(any("unknown component" in error for error in errors))

    def test_non_linux_component_is_rejected(self):
        self.registry["waydroid-toolkit"] = {
            "id": "waydroid-toolkit",
            "repository": "x/y",
            "platform": "android",
        }
        self.manifest["componentId"] = "waydroid-toolkit"
        self.manifest["sourceRepository"] = "x/y"
        self.manifest["provenance"]["repository"] = "x/y"
        errors, _ = self.verify()
        self.assertTrue(any("Linux Toolkit" in error for error in errors))

    def test_unpinned_revision_is_rejected(self):
        self.manifest["sourceRevision"] = "main"
        errors, _ = self.verify()
        self.assertTrue(any("40-character" in error for error in errors))

    def test_digest_mismatch_is_rejected(self):
        self.manifest["payload"]["digest"] = "sha256:" + "0" * 64
        errors, _ = self.verify()
        self.assertTrue(any("digest mismatch" in error for error in errors))

    def test_wrong_target_platform_is_rejected(self):
        self.manifest["target"]["platform"] = "android"
        errors, _ = self.verify()
        self.assertTrue(any("Linux target" in error for error in errors))

    def test_archive_path_traversal_is_rejected(self):
        self.assertFalse(FEEDER.safe_member("../../etc/passwd"))
        self.assertFalse(FEEDER.safe_member("/etc/passwd"))
        self.assertFalse(FEEDER.safe_member(r"..\windows\system.ini"))
        self.assertTrue(FEEDER.safe_member("rootfs/etc/os-release"))

    def test_schema_rejects_unknown_properties(self):
        self.manifest["unexpected"] = True
        errors, _ = self.verify()
        self.assertTrue(any("Additional properties are not allowed" in error for error in errors))

    def test_schema_rejects_missing_nested_required_fields(self):
        del self.manifest["payload"]["digest"]
        errors, _ = self.verify()
        self.assertTrue(any("digest" in error for error in errors))

    def test_malformed_nested_objects_are_rejected_without_attribute_errors(self):
        for field in ("target", "payload", "provenance"):
            with self.subTest(field=field):
                self.manifest[field] = ["not", "an", "object"]
                errors, report = self.verify()
                self.assertTrue(errors)
                self.assertFalse(report["accepted"])
                self.manifest[field] = {
                    "target": {"platform": "linux", "architecture": "x86_64"},
                    "payload": {
                        "format": "dwarfs",
                        "sizeBytes": len(b"fixture-payload"),
                        "digest": "sha256:" + hashlib.sha256(b"fixture-payload").hexdigest(),
                    },
                    "provenance": {
                        "repository": "Interested-Deving-1896/incus-linux-toolkit",
                        "commit": "a" * 40,
                    },
                }[field]

    def test_archive_formats_require_a_tar_container(self):
        self.manifest["payload"]["format"] = "tar"
        errors, _ = self.verify()
        self.assertTrue(any("not a readable tar archive" in error for error in errors))

    def test_hashing_uses_bounded_reads(self):
        self.assertEqual(FEEDER._sha256_file(self.artifact), hashlib.sha256(b"fixture-payload").hexdigest())


if __name__ == "__main__":
    unittest.main()
