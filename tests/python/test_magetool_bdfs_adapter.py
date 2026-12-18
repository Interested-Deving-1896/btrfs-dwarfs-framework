"""Offline safety and determinism tests for the MageTool BDFS adapter."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "magetool-bdfs-audit.py"
SPEC = importlib.util.spec_from_file_location("magetool_bdfs_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class MageToolAdapterTests(unittest.TestCase):
    def test_output_is_deterministic_and_sorted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "z.txt").write_text("z")
            (root / "a.txt").write_text("a")
            first = MODULE.audit_workspace(root)
            second = MODULE.audit_workspace(root)
            self.assertEqual(first, second)
            self.assertEqual([x["path"] for x in first["entries"]], ["a.txt", "z.txt"])
            self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))

    def test_secret_findings_never_include_matched_value_or_snippet(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config.txt").write_text("api_key = 'super-secret-value-12345'\n")
            result = MODULE.audit_workspace(root)
            self.assertEqual(result["findings"][0]["rule"], "credential-assignment")
            serialized = json.dumps(result)
            self.assertNotIn("super-secret-value-12345", serialized)
            self.assertNotIn("api_key =", serialized)

    def test_symlink_is_recorded_without_following_target(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root, external = Path(tmp), Path(outside)
            (external / "private.txt").write_text("outside")
            try:
                (root / "outside").symlink_to(external, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            result = MODULE.audit_workspace(root)
            link = next(x for x in result["entries"] if x["path"] == "outside")
            self.assertEqual(link, {"path": "outside", "type": "symlink", "escape": True})
            self.assertNotIn("outside/private.txt", [x["path"] for x in result["entries"]])

    def test_internal_symlink_is_recorded_without_following(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "inside").mkdir()
            (root / "inside" / "file.txt").write_text("inside")
            try:
                (root / "alias").symlink_to(root / "inside", target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            result = MODULE.audit_workspace(root)
            link = next(x for x in result["entries"] if x["path"] == "alias")
            self.assertEqual(link, {"path": "alias", "type": "symlink", "escape": False})
            self.assertNotIn("alias/file.txt", [x["path"] for x in result["entries"]])

    def test_rejects_non_directory_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            file_path = Path(tmp) / "file"
            file_path.write_text("x")
            with self.assertRaises(ValueError):
                MODULE.audit_workspace(file_path)

    def test_enforces_file_count_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a").write_text("a")
            (root / "b").write_text("b")
            with self.assertRaises(MODULE.AuditLimitError):
                MODULE.audit_workspace(root, max_files=1)

    def test_enforces_per_file_and_total_byte_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "large").write_text("12345")
            with self.assertRaises(MODULE.AuditLimitError):
                MODULE.audit_workspace(root, max_file_bytes=4)
            with self.assertRaises(MODULE.AuditLimitError):
                MODULE.audit_workspace(root, max_file_bytes=8, max_total_bytes=4)

    def test_enforces_directory_depth(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "one" / "two").mkdir(parents=True)
            with self.assertRaises(MODULE.AuditLimitError):
                MODULE.audit_workspace(root, max_depth=1)


if __name__ == "__main__":
    unittest.main()
