"""Offline tests for the read-only ARPE Cargo planner."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "arpe-inspect.py"
SPEC = importlib.util.spec_from_file_location("arpe_inspect", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class ArpeInspectTests(unittest.TestCase):
    def make_project(self, root: Path, *, lock=True, toolchain=True):
        (root / "Cargo.toml").write_text(
            '[workspace]\nmembers = ["crates/*"]\nresolver = "2"\n', encoding="utf-8"
        )
        crate = root / "crates" / "sample"
        crate.mkdir(parents=True)
        (crate / "Cargo.toml").write_text(
            '[package]\nname = "sample"\nversion = "0.1.0"\nedition = "2021"\n',
            encoding="utf-8",
        )
        if lock:
            (root / "Cargo.lock").write_text(
                'version = 3\n\n[[package]]\nname = "sample"\nversion = "0.1.0"\n',
                encoding="utf-8",
            )
        if toolchain:
            (root / "rust-toolchain.toml").write_text(
                '[toolchain]\nchannel = "1.84.1"\n', encoding="utf-8"
            )

    def test_pinned_workspace_produces_read_only_deterministic_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_project(root)
            first = MODULE.inspect_project(root, "x86_64-unknown-linux-gnu")
            second = MODULE.inspect_project(root, "x86_64-unknown-linux-gnu")
            self.assertEqual(first, second)
            self.assertEqual(first["status"], "ready-for-build-qualification")
            self.assertTrue(first["plan_only"])
            self.assertFalse(first["execution_enabled"])
            self.assertFalse(first["publication_enabled"])
            self.assertEqual([item["name"] for item in first["crates"]], ["sample"])

    def test_plan_is_independent_of_checkout_directory(self):
        with tempfile.TemporaryDirectory() as first_tmp, tempfile.TemporaryDirectory() as second_tmp:
            first_root = Path(first_tmp)
            second_root = Path(second_tmp)
            self.make_project(first_root)
            self.make_project(second_root)
            first = MODULE.inspect_project(first_root, "x86_64-unknown-linux-gnu")
            second = MODULE.inspect_project(second_root, "x86_64-unknown-linux-gnu")
            self.assertEqual(first, second)

    def test_missing_lockfile_and_toolchain_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_project(root, lock=False, toolchain=False)
            plan = MODULE.inspect_project(root, "x86_64-unknown-linux-gnu")
            self.assertEqual(plan["status"], "blocked")
            self.assertTrue(any("Cargo.lock is missing" in item for item in plan["blockers"]))
            self.assertTrue(any("toolchain is not pinned" in item for item in plan["blockers"]))

    def test_unpinned_git_lock_entry_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_project(root)
            (root / "Cargo.lock").write_text(
                'version = 3\n\n[[package]]\nname = "gitdep"\nversion = "1.0.0"\n'
                'source = "git+https://example.invalid/repo"\n', encoding="utf-8"
            )
            plan = MODULE.inspect_project(root, "x86_64-unknown-linux-gnu")
            self.assertEqual(plan["status"], "blocked")
            self.assertTrue(any("not commit-pinned" in item for item in plan["blockers"]))

    def test_target_is_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_project(root)
            plan = MODULE.inspect_project(root, "")
            self.assertEqual(plan["status"], "blocked")
            self.assertTrue(any("target triple" in item for item in plan["blockers"]))


if __name__ == "__main__":
    unittest.main()
