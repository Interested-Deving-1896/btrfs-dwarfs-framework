import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from plan import API_VERSION, ManifestError, build_plan, validate_manifest


class AppScalePlanTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(
            (ROOT / "examples" / "hello-python.json").read_text(encoding="utf-8")
        )

    def test_fixture_builds_offline_plan(self):
        plan = build_plan(self.manifest)
        self.assertEqual(plan["apiVersion"], API_VERSION)
        self.assertEqual(plan["execution"]["mode"], "offline-plan-only")
        self.assertFalse(plan["execution"]["performed"])
        self.assertFalse(plan["execution"]["deploymentAuthorized"])
        self.assertEqual(plan["capabilityReport"]["unverifiedCapabilities"],
                         ["http", "task-queue"])
        self.assertEqual(plan["capabilityReport"]["verification"], "required")

    def test_plan_is_deterministic(self):
        self.assertEqual(build_plan(self.manifest), build_plan(self.manifest))

    def test_capabilities_are_sorted_and_deduplicated(self):
        self.manifest["spec"]["capabilities"] = ["zeta", "alpha", "zeta"]
        plan = build_plan(self.manifest)
        self.assertEqual(plan["capabilityReport"]["requested"], ["alpha", "zeta"])

    def test_missing_runtime_version_is_rejected(self):
        del self.manifest["spec"]["runtime"]["version"]
        with self.assertRaises(ManifestError):
            validate_manifest(self.manifest)

    def test_unknown_api_version_is_rejected(self):
        self.manifest["apiVersion"] = "bdfs.appscale/v9"
        with self.assertRaises(ManifestError):
            validate_manifest(self.manifest)

    def test_empty_capability_is_rejected(self):
        self.manifest["spec"]["capabilities"] = [" "]
        with self.assertRaises(ManifestError):
            validate_manifest(self.manifest)

    def test_runtime_not_in_reference_list_is_reported_not_rejected(self):
        self.manifest["spec"]["runtime"]["name"] = "ruby"
        plan = build_plan(self.manifest)
        self.assertFalse(plan["capabilityReport"]["runtimeListedInReferenceReadme"])
        self.assertEqual(plan["capabilityReport"]["verification"], "required")


if __name__ == "__main__":
    unittest.main()
