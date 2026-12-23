import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "integrations" / "overlay_engine"))
import snapshot


class SnapshotTests(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sub").mkdir()
            (root / "sub" / "file").write_bytes(b"abc")
            (root / ".git").mkdir()
            (root / ".git" / "ignored").write_text("metadata")
            self.assertEqual(snapshot.snapshot(root), {"sub/file": hashlib.sha256(b"abc").hexdigest()})

    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "file").write_text("x")
            (root / "link").symlink_to("file")
            with self.assertRaises(ValueError):
                snapshot.snapshot(root)


if __name__ == "__main__":
    unittest.main()
