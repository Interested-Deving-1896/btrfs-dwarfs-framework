"""Safety and determinism tests for the read-only BDFS tree inventory."""
import hashlib
import tempfile
import unittest
from pathlib import Path
import importlib.util

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-tree-inventory.py"
SPEC = importlib.util.spec_from_file_location("bdfs_tree_inventory", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class TreeInventoryTests(unittest.TestCase):
    def test_inventory_is_sorted_and_hashes_regular_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "z.txt").write_text("z")
            (root / "a.txt").write_text("alpha")
            (root / "dir").mkdir()
            result = MODULE.inventory(root, "repository-source", "test-tree")
            paths = [entry["path"] for entry in result["entries"]]
            self.assertEqual(paths, sorted(paths))
            file_entry = next(entry for entry in result["entries"] if entry["path"] == "a.txt")
            self.assertEqual(file_entry["sha256"], hashlib.sha256(b"alpha").hexdigest())
            self.assertEqual(file_entry["size"], 5)
            self.assertEqual(file_entry["content_digest"], {
                "schema_version": "1.0",
                "algorithm": "sha-256",
                "encoding": "hex-lower",
                "scope": "file",
                "canonicalization": "raw-bytes-v1",
                "subject": "a.txt",
                "value": hashlib.sha256(b"alpha").hexdigest(),
                "size_bytes": 5,
            })

    def test_symlink_is_recorded_but_not_followed(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = Path(tmp)
            secret = Path(outside) / "secret.txt"
            secret.write_text("not inside root")
            try:
                (root / "external").symlink_to(Path(outside), target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are unavailable")
            result = MODULE.inventory(root, "repository-source", "test-links")
            link = next(entry for entry in result["entries"] if entry["path"] == "external")
            self.assertEqual(link["type"], "symlink")
            self.assertEqual(link["symlink_target"], str(Path(outside)))
            self.assertNotIn("external/secret.txt", [entry["path"] for entry in result["entries"]])

    def test_excludes_are_applied_to_subtrees(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / ".git" / "config").write_text("secret")
            (root / "src").mkdir()
            (root / "src" / "main.c").write_text("int main(void) {}")
            result = MODULE.inventory(root, "repository-source", "test-excludes", excludes=(".git",))
            self.assertEqual([entry["path"] for entry in result["entries"]], ["src", "src/main.c"])

    def test_rejects_unsafe_relative_components(self):
        with self.assertRaises(ValueError):
            MODULE.safe_relative(("..", "escape"))

    def test_rejects_non_directory_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            file_path = Path(tmp) / "file"
            file_path.write_text("x")
            with self.assertRaises(ValueError):
                MODULE.inventory(file_path, "repository-source", "test-file")


if __name__ == "__main__":
    unittest.main()
