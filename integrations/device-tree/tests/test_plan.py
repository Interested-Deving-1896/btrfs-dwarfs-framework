import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from plan import ManifestError, build_plan, validate_manifest
FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "raspberry-pi-4.json"

class DeviceTreePlanTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(FIXTURE.read_text(encoding="utf-8"))
    def test_fixture_builds_plan_only(self):
        plan = build_plan(self.manifest)
        self.assertEqual(plan["engine"], "agnostic-device-tree")
        self.assertEqual(plan["target"]["architecture"], "aarch64")
        self.assertFalse(plan["execution"]["compiler_invoked"])
        self.assertFalse(plan["execution"]["boot_media_written"])
        self.assertFalse(plan["execution"]["device_flashed"])
    def test_deterministic_ordering_and_deduplication(self):
        self.manifest["spec"]["compatible"].append("brcm,bcm2711")
        self.manifest["spec"]["bootloaders"].reverse()
        first, second = build_plan(self.manifest), build_plan(self.manifest)
        self.assertEqual(first, second)
        self.assertEqual(first["target"]["compatible"].count("brcm,bcm2711"), 1)
    def test_rejects_unknown_architecture(self):
        self.manifest["spec"]["architecture"] = "mips"
        with self.assertRaises(ManifestError): validate_manifest(self.manifest)
    def test_rejects_missing_compatible(self):
        self.manifest["spec"]["compatible"] = []
        with self.assertRaises(ManifestError): validate_manifest(self.manifest)
    def test_rejects_unknown_top_level_field(self):
        self.manifest["unexpected"] = True
        with self.assertRaises(ManifestError): validate_manifest(self.manifest)
    def test_rejects_unknown_spec_field(self):
        self.manifest["spec"]["flash"] = True
        with self.assertRaises(ManifestError): validate_manifest(self.manifest)
    def test_rejects_invalid_provenance_digest(self):
        self.manifest["spec"]["provenance"] = {"sha256": "not-a-digest"}
        with self.assertRaises(ManifestError): build_plan(self.manifest)

if __name__ == "__main__":
    unittest.main()
