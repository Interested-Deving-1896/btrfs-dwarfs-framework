"""Unit and disposable-filesystem tests for AADE."""
import errno
import importlib.util
import os
import platform
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-atomic-directory.py"
SPEC = importlib.util.spec_from_file_location("bdfs_atomic_directory", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)
REAL_OPEN = os.open


class AtomicDirectoryTests(unittest.TestCase):
    def test_rejects_unsafe_names_and_modes_before_syscall(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent_fd = REAL_OPEN(tmp, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                for name in ("", ".", "..", "../escape", "a/b", "a\\b", "bad\x00name"):
                    fd, result = MODULE.create_directory_at(parent_fd, name)
                    self.assertIsNone(fd)
                    self.assertEqual(result["status"], "invalid_request")
                fd, result = MODULE.create_directory_at(parent_fd, "safe", 0o1777)
                self.assertIsNone(fd)
                self.assertEqual(result["status"], "invalid_request")
            finally:
                os.close(parent_fd)

    def test_non_linux_is_explicitly_unsupported(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent_fd = REAL_OPEN(tmp, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                with mock.patch.object(MODULE.platform, "system", return_value="Other"):
                    fd, result = MODULE.create_directory_at(parent_fd, "child")
                self.assertIsNone(fd)
                self.assertEqual(result["status"], "unsupported")
                self.assertFalse(result["atomic"])
            finally:
                os.close(parent_fd)

    def test_open_uses_required_atomic_flag_combination_and_returns_descriptor(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent_fd = REAL_OPEN(tmp, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            real_dir_fd = None

            def simulated_atomic_open(name, flags, mode, *, dir_fd):
                nonlocal real_dir_fd
                self.assertEqual(name, "child")
                self.assertTrue(flags & os.O_CREAT)
                self.assertTrue(flags & os.O_DIRECTORY)
                self.assertTrue(flags & os.O_EXCL)
                Path(tmp, name).mkdir(mode=mode)
                real_dir_fd = REAL_OPEN(name, os.O_RDONLY | os.O_DIRECTORY, dir_fd=dir_fd)
                return real_dir_fd

            try:
                with mock.patch.object(MODULE.platform, "system", return_value="Linux"), \
                     mock.patch.object(MODULE, "DIR_FD_OPEN_SUPPORTED", True), \
                     mock.patch.object(MODULE.os, "open", side_effect=simulated_atomic_open):
                    fd, result = MODULE.create_directory_at(parent_fd, "child")
                self.assertEqual(fd, real_dir_fd)
                self.assertEqual(result["status"], "created_atomic")
                self.assertTrue(result["atomic"])
                self.assertEqual(result["directory"]["inode"], os.fstat(fd).st_ino)
                os.close(fd)
            finally:
                os.close(parent_fd)

    def test_existing_entry_is_not_reused_or_opened(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent_fd = REAL_OPEN(tmp, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            Path(tmp, "existing").mkdir()
            try:
                if platform.system() == "Linux":
                    fd, result = MODULE.create_directory_at(parent_fd, "existing")
                    self.assertIsNone(fd)
                    if result["status"] == "unsupported":
                        self.skipTest("runner kernel/filesystem lacks atomic directory create-and-open")
                    self.assertEqual(result["status"], "already_exists")
                else:
                    self.skipTest("Linux-specific interface")
            finally:
                os.close(parent_fd)

    def test_unsupported_kernel_or_filesystem_is_not_downgraded(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent_fd = REAL_OPEN(tmp, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                with mock.patch.object(MODULE.platform, "system", return_value="Linux"), \
                     mock.patch.object(MODULE, "DIR_FD_OPEN_SUPPORTED", True), \
                     mock.patch.object(MODULE.os, "open", side_effect=OSError(errno.EOPNOTSUPP, "unsupported")):
                    fd, result = MODULE.create_directory_at(parent_fd, "child")
                self.assertIsNone(fd)
                self.assertEqual(result["status"], "unsupported")
                self.assertFalse(result["atomic"])
            finally:
                os.close(parent_fd)

    def test_older_kernel_einval_is_unsupported_not_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent_fd = REAL_OPEN(tmp, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                with mock.patch.object(MODULE.platform, "system", return_value="Linux"), \
                     mock.patch.object(MODULE, "DIR_FD_OPEN_SUPPORTED", True), \
                     mock.patch.object(MODULE.os, "open", side_effect=OSError(errno.EINVAL, "unsupported flags")):
                    fd, result = MODULE.create_directory_at(parent_fd, "child")
                self.assertIsNone(fd)
                self.assertEqual(result["status"], "unsupported")
            finally:
                os.close(parent_fd)

    def test_real_kernel_probe_is_conditional_and_never_claims_degraded_success(self):
        if platform.system() != "Linux":
            self.skipTest("Linux-specific interface")
        with tempfile.TemporaryDirectory() as tmp:
            parent_fd = REAL_OPEN(tmp, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                fd, result = MODULE.create_directory_at(parent_fd, "probe")
                if result["status"] == "created_atomic":
                    self.assertTrue(stat.S_ISDIR(os.fstat(fd).st_mode))
                    os.close(fd)
                else:
                    self.assertIn(result["status"], {"unsupported", "permission_denied", "io_error"})
                    self.assertFalse(result["atomic"])
            finally:
                os.close(parent_fd)


if __name__ == "__main__":
    unittest.main()
