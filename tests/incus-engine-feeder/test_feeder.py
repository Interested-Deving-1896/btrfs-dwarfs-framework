import hashlib, importlib.util, json, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "integrations/incus-engine-subsystem/feeder/validate_artifact.py"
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
        self.registry = {"linux-toolkit": {"id":"linux-toolkit","repository":"Interested-Deving-1896/incus-linux-toolkit","platform":"linux"}}
        self.manifest = {
            "schemaVersion":"1.0","componentId":"linux-toolkit",
            "sourceRepository":"Interested-Deving-1896/incus-linux-toolkit",
            "sourceRevision":"a"*40,"buildProfile":"incus-engine-subsystem",
            "target":{"platform":"linux","architecture":"x86_64"},
            "kind":"rootfs","payload":{"format":"dwarfs","sizeBytes":len(b"fixture-payload"),"digest":"sha256:"+sha},
            "provenance":{"repository":"Interested-Deving-1896/incus-linux-toolkit","commit":"a"*40},
            "license":"Apache-2.0"
        }

    def test_upstream_registry_fixture_is_parsed_and_identity_checked(self):
        fixture = ROOT / "tests/incus-engine-feeder/fixtures/components.yml"
        registry = FEEDER.load_registry(fixture)
        self.assertEqual(set(registry), {"linux-toolkit", "waydroid-toolkit", "macos-toolkit", "windows-toolkit", "image-server"})
        self.assertEqual(registry["linux-toolkit"]["platform"], "linux")

    def test_valid_linux_artifact_is_accepted_without_side_effects(self):
        errors, report = FEEDER.verify(self.registry, self.manifest, self.artifact)
        self.assertEqual(errors, [])
        self.assertTrue(report["accepted"])
        self.assertEqual(report["execution"], "none")
        self.assertFalse(report["imported"])
        self.assertFalse(report["published"])

    def test_unknown_component_is_rejected(self):
        self.manifest["componentId"] = "unknown"
        errors, _ = FEEDER.verify(self.registry, self.manifest, self.artifact)
        self.assertTrue(any("unknown component" in e for e in errors))

    def test_non_linux_component_is_rejected(self):
        self.registry["waydroid-toolkit"] = {"id":"waydroid-toolkit","repository":"x/y","platform":"android"}
        self.manifest["componentId"] = "waydroid-toolkit"
        self.manifest["sourceRepository"] = "x/y"
        self.manifest["provenance"]["repository"] = "x/y"
        errors, _ = FEEDER.verify(self.registry, self.manifest, self.artifact)
        self.assertTrue(any("Linux Toolkit" in e for e in errors))

    def test_unpinned_revision_is_rejected(self):
        self.manifest["sourceRevision"] = "main"
        errors, _ = FEEDER.verify(self.registry, self.manifest, self.artifact)
        self.assertTrue(any("immutable" in e for e in errors))

    def test_digest_mismatch_is_rejected(self):
        self.manifest["payload"]["digest"] = "sha256:" + "0"*64
        errors, _ = FEEDER.verify(self.registry, self.manifest, self.artifact)
        self.assertTrue(any("digest mismatch" in e for e in errors))

    def test_wrong_target_platform_is_rejected(self):
        self.manifest["target"]["platform"] = "android"
        errors, _ = FEEDER.verify(self.registry, self.manifest, self.artifact)
        self.assertTrue(any("Linux target" in e for e in errors))

    def test_archive_path_traversal_is_rejected(self):
        self.assertFalse(FEEDER.safe_member("../../etc/passwd"))
        self.assertFalse(FEEDER.safe_member("/etc/passwd"))
        self.assertTrue(FEEDER.safe_member("rootfs/etc/os-release"))

if __name__ == "__main__":
    unittest.main()
