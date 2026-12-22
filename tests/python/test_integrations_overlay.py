import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "integrations" / "overlay_engine"))
import plan  # noqa: E402


class IntegrationsOverlayTests(unittest.TestCase):
    def setUp(self):
        self.registry_path = ROOT / "integrations" / "overlay-registry.json"
        self.registry = plan.load_registry(self.registry_path)

    def test_registry_covers_current_submodule_inventory(self):
        self.assertEqual(len(self.registry["integrations"]), 15)
        names = {item["name"] for item in self.registry["integrations"]}
        self.assertIn("bootc", names)
        self.assertIn("incus-os", names)
        self.assertIn("ostree", names)

    def test_every_entry_has_distinct_paths_and_full_pin(self):
        for item in self.registry["integrations"]:
            self.assertNotEqual(item["upstream_path"], item["overlay_path"])
            self.assertRegex(item["pinned_commit"], r"^[0-9a-f]{40}$")

    def test_registry_matches_gitmodules_and_head_gitlinks(self):
        plan.validate_git_metadata(ROOT, self.registry)

    def test_plan_is_deterministic_and_read_only(self):
        first = plan.build_plan(self.registry)
        second = plan.build_plan(self.registry)
        self.assertEqual(first, second)
        self.assertEqual(first["mode"], "offline-plan-only")
        self.assertFalse(first["safety"]["automatic_overwrite"])
        self.assertFalse(first["safety"]["repository_writes"])
        self.assertTrue(all(not op["writes_performed"] for op in first["operations"]))

    def test_registry_rejects_non_immutable_pin(self):
        bad = json.loads(json.dumps(self.registry))
        bad["integrations"][0]["pinned_commit"] = "main"
        with self.assertRaises(plan.RegistryError):
            plan.load_registry_from_document(bad)

    def test_rejects_path_traversal(self):
        bad = json.loads(json.dumps(self.registry))
        bad["integrations"][0]["overlay_path"] = "integrations/../outside"
        with self.assertRaises(plan.RegistryError):
            plan.load_registry_from_document(bad)


if __name__ == "__main__":
    unittest.main()
