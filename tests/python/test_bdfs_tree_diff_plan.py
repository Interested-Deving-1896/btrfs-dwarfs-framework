"""Tests for deterministic, non-executable FHE/DTE tree reconciliation plans."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-tree-diff-plan.py"
SPEC = importlib.util.spec_from_file_location("bdfs_tree_diff_plan", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def manifest(manifest_id, entries, root_kind="target-rootfs", profile_id="fixture"):
    return {
        "schema_version": "1.0",
        "manifest_id": manifest_id,
        "root_kind": root_kind,
        "profile_id": profile_id,
        "entries": entries,
    }


class TreeDiffPlanTests(unittest.TestCase):
    def test_plan_reports_add_remove_content_mode_and_symlink_changes(self):
        digest_a = "a" * 64
        digest_b = "b" * 64
        expected = manifest("expected-tree", [
            {"path": "etc", "type": "directory", "mode": "0755"},
            {"path": "etc/new.conf", "type": "file", "mode": "0644", "size": 3, "sha256": digest_b},
            {"path": "etc/change.conf", "type": "file", "mode": "0600", "size": 4, "sha256": digest_b},
            {"path": "var/link", "type": "symlink", "mode": "0777", "symlink_target": "../new"},
        ])
        actual = manifest("actual-tree", [
            {"path": "etc", "type": "directory", "mode": "0700"},
            {"path": "etc/change.conf", "type": "file", "mode": "0644", "size": 4, "sha256": digest_a},
            {"path": "old.conf", "type": "file", "mode": "0644", "size": 3, "sha256": digest_a},
            {"path": "var/link", "type": "symlink", "mode": "0777", "symlink_target": "../old"},
        ])
        plan = MODULE.compare(expected, actual, "test-plan")
        actions = [(item["action"], item["path"]) for item in plan["operations"]]
        self.assertIn(("remove_entry", "old.conf"), actions)
        self.assertIn(("create_file", "etc/new.conf"), actions)
        self.assertIn(("replace_file_content", "etc/change.conf"), actions)
        self.assertIn(("replace_symlink_target", "var/link"), actions)
        self.assertIn(("set_mode", "etc"), actions)
        self.assertFalse(plan["executable"])
        self.assertTrue(plan["plan_only"])

    def test_plan_is_deterministic_and_marks_destructive_operations(self):
        entry = {"path": "a", "type": "file", "mode": "0644", "size": 1, "sha256": "a" * 64}
        expected = manifest("want", [entry])
        actual = manifest("have", [])
        first = MODULE.compare(expected, actual)
        second = MODULE.compare(expected, actual)
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))
        self.assertFalse(first["operations"][0]["destructive"])

    def test_rejects_duplicate_and_traversal_paths(self):
        base = {"schema_version": "1.0", "manifest_id": "test-id", "root_kind": "target-rootfs",
                "entries": [{"path": "../escape", "type": "directory", "mode": "0755"}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text(json.dumps(base))
            with self.assertRaises(ValueError):
                MODULE.load_manifest(path)
            base["entries"] = [
                {"path": "dup", "type": "directory", "mode": "0755"},
                {"path": "dup", "type": "directory", "mode": "0755"},
            ]
            path.write_text(json.dumps(base))
            with self.assertRaises(ValueError):
                MODULE.load_manifest(path)

    def test_rejects_mismatched_root_kinds_and_profiles(self):
        base = manifest("one", [])
        with self.assertRaises(ValueError):
            MODULE.compare(base, manifest("two", [], root_kind="repository-source"))
        with self.assertRaises(ValueError):
            MODULE.compare(base, manifest("two", [], profile_id="other"))


    def test_rejects_absolute_empty_and_drive_qualified_symlink_targets(self):
        targets = ("/etc/passwd", "", "C:/Windows", "C:relative", "\\\\server\\share")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad-symlink.json"
            for target in targets:
                document = manifest("bad-symlink", [
                    {"path": "etc/link", "type": "symlink", "mode": "0777",
                     "symlink_target": target},
                ])
                path.write_text(json.dumps(document))
                with self.subTest(target=target), self.assertRaises(ValueError):
                    MODULE.load_manifest(path)

    def test_rejects_symlink_targets_that_escape_manifest_root(self):
        cases = (
            ("link", "../escape"),
            ("a/link", "../../escape"),
            ("a/b/link", "../../../escape"),
            ("a/b/link", "../../../../escape"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "escaping-symlink.json"
            for link_path, target in cases:
                document = manifest("escaping-link", [
                    {"path": link_path, "type": "symlink", "mode": "0777",
                     "symlink_target": target},
                ])
                path.write_text(json.dumps(document))
                with self.subTest(link_path=link_path, target=target), self.assertRaises(ValueError):
                    MODULE.load_manifest(path)

    def test_accepts_safe_in_root_relative_symlink_targets(self):
        cases = (("var/link", "../new"), ("a/b/link", "../../safe"),
                 ("a/b/link", "../sibling"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "safe-symlink.json"
            for link_path, target in cases:
                document = manifest("safe-link", [
                    {"path": link_path, "type": "symlink", "mode": "0777",
                     "symlink_target": target},
                ])
                path.write_text(json.dumps(document))
                with self.subTest(link_path=link_path, target=target):
                    loaded = MODULE.load_manifest(path)
                    self.assertEqual(loaded["_entries_by_path"][link_path]["symlink_target"], target)

    def test_compare_revalidates_symlinks_in_expected_and_actual_manifests(self):
        unsafe = {"path": "etc/link", "type": "symlink", "mode": "0777",
                  "symlink_target": "/outside"}
        with self.subTest(manifest="expected"), self.assertRaises(ValueError):
            MODULE.compare(manifest("expected", [unsafe]), manifest("actual", []))
        with self.subTest(manifest="actual"), self.assertRaises(ValueError):
            MODULE.compare(manifest("expected", []), manifest("actual", [unsafe]))


if __name__ == "__main__":
    unittest.main()
