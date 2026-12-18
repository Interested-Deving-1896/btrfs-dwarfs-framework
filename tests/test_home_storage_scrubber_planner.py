# SPDX-License-Identifier: GPL-2.0-or-later
import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "home_storage_scrubber"))
from planner import PlanError, build_plan, build_result, verify_plan  # noqa: E402


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.inventory = json.loads(
            (ROOT / "tests/fixtures/home-storage-scrubber/inventory-v1.json").read_text()
        )

    def test_plan_is_deterministic_and_read_only(self):
        first = build_plan(self.inventory)
        second = build_plan(self.inventory)
        self.assertEqual(first, second)
        self.assertFalse(first["side_effects"])
        self.assertFalse(first["live_execution"])
        self.assertEqual(first["actions"][0]["status"], "planned_read_only")

    def test_mutations_are_blocked_not_executed(self):
        plan = build_plan(self.inventory, {"requested_operations": ["btrfs_scrub_repair", "device_write", "file_replace"]})
        self.assertTrue(all(a["status"] == "blocked_separate_authorization" for a in plan["actions"]))
        self.assertTrue(all(a["authorization_required"] for a in plan["actions"]))

    def test_scope_escape_rejected(self):
        bad = copy.deepcopy(self.inventory)
        bad["entries"][1]["path"] = "/home/example/../outside"
        with self.assertRaises(PlanError):
            build_plan(bad)

    def test_duplicate_ids_rejected(self):
        bad = copy.deepcopy(self.inventory)
        bad["entries"][1]["id"] = bad["entries"][0]["id"]
        with self.assertRaises(PlanError):
            build_plan(bad)

    def test_duplicate_paths_rejected(self):
        bad = copy.deepcopy(self.inventory)
        bad["entries"][1]["path"] = bad["entries"][0]["path"]
        with self.assertRaises(PlanError):
            build_plan(bad)

    def test_symlink_resolution_rejected(self):
        bad = copy.deepcopy(self.inventory)
        bad["entries"][1]["is_symlink"] = True
        bad["entries"][1]["resolved_path"] = "/etc/passwd"
        with self.assertRaises(PlanError):
            build_plan(bad)

    def test_undeclared_mount_boundary_rejected(self):
        bad = copy.deepcopy(self.inventory)
        bad["entries"][1]["mount_boundary"] = True
        with self.assertRaises(PlanError):
            build_plan(bad)

    def test_inventory_drift_invalidates_plan(self):
        plan = build_plan(self.inventory)
        changed = copy.deepcopy(self.inventory)
        changed["entries"][1]["content_sha256"] = "b" * 64
        result = verify_plan(plan, changed)
        self.assertEqual(result["status"], "stale")
        self.assertTrue(result["replan_required"])

    def test_unchanged_inventory_keeps_plan_current(self):
        plan = build_plan(self.inventory)
        self.assertEqual(verify_plan(plan, self.inventory)["status"], "current")

    def test_unknown_domain_rejected(self):
        bad = copy.deepcopy(self.inventory)
        bad["domain"] = "wipe_everything"
        with self.assertRaises(PlanError):
            build_plan(bad)


    def test_result_reconciliation_is_deterministic_and_non_executing(self):
        plan = build_plan(self.inventory)
        evidence = [{"adapter_id": "fixture.metadata", "status": "passed",
                     "evidence_sha256": "d" * 64, "coverage": ["acl", "xattr"],
                     "warnings": []}]
        result = build_result(plan, evidence)
        self.assertEqual(result, build_result(plan, evidence))
        self.assertEqual(result["overall_status"], "passed")
        self.assertFalse(result["execution_performed"])
        self.assertFalse(result["side_effects"])

    def test_partial_and_failed_evidence_are_not_collapsed_to_success(self):
        plan = build_plan(self.inventory)
        partial = build_result(plan, [{"adapter_id": "a", "status": "unknown"}])
        failed = build_result(plan, [{"adapter_id": "a", "status": "failed"}])
        self.assertEqual(partial["overall_status"], "partial")
        self.assertEqual(failed["overall_status"], "failed")

    def test_duplicate_adapter_ids_rejected(self):
        plan = build_plan(self.inventory)
        evidence = [{"adapter_id": "a", "status": "passed"}, {"adapter_id": "a", "status": "passed"}]
        with self.assertRaises(PlanError):
            build_result(plan, evidence)

    def test_tampered_plan_rejected(self):
        plan = build_plan(self.inventory)
        plan["domain"] = "storage_device_metadata"
        with self.assertRaises(PlanError):
            build_result(plan)

    def test_unknown_evidence_status_rejected(self):
        plan = build_plan(self.inventory)
        with self.assertRaises(PlanError):
            build_result(plan, [{"adapter_id": "a", "status": "maybe"}])

if __name__ == "__main__":
    unittest.main()
