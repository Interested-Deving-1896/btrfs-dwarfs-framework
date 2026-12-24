import os
import tempfile
import unittest
from pathlib import Path

sys_path = Path(__file__).resolve().parents[2] / "integrations" / "agnostic-app-project"
import sys
sys.path.insert(0, str(sys_path))
from output_policy import OutputPolicyError, validate_output_tree


class QuarantinedOutputPolicyTests(unittest.TestCase):
    def test_accepts_regular_nested_files_and_returns_deterministic_inventory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "nested").mkdir()
            (root / "z.txt").write_text("z", encoding="utf-8")
            (root / "nested" / "a.txt").write_text("abc", encoding="utf-8")
            result = validate_output_tree(root)
            self.assertEqual([item["path"] for item in result["files"]],
                             ["nested/a.txt", "z.txt"])
            self.assertEqual(result["file_count"], 2)
            self.assertEqual(result["total_bytes"], 4)
            self.assertFalse(result["attestation_verified"])

    def test_rejects_symlinks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "target"
            target.write_text("secret", encoding="utf-8")
            (root / "link").symlink_to(target)
            with self.assertRaises(OutputPolicyError):
                validate_output_tree(root)

    def test_rejects_hardlinks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            source.write_text("data", encoding="utf-8")
            os.link(source, root / "second")
            with self.assertRaises(OutputPolicyError):
                validate_output_tree(root)

    def test_rejects_special_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            os.mkfifo(root / "pipe")
            with self.assertRaises(OutputPolicyError):
                validate_output_tree(root)

    def test_rejects_file_and_total_size_limits(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "large").write_bytes(b"12345")
            with self.assertRaises(OutputPolicyError):
                validate_output_tree(root, max_file_bytes=4)
            with self.assertRaises(OutputPolicyError):
                validate_output_tree(root, max_total_bytes=4)

    def test_rejects_file_count_limit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "a").write_text("a", encoding="utf-8")
            (root / "b").write_text("b", encoding="utf-8")
            with self.assertRaises(OutputPolicyError):
                validate_output_tree(root, max_files=1)

    def test_rejects_symlink_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            real = base / "real"
            real.mkdir()
            link = base / "link"
            link.symlink_to(real, target_is_directory=True)
            with self.assertRaises(OutputPolicyError):
                validate_output_tree(link)


if __name__ == "__main__":
    unittest.main()
