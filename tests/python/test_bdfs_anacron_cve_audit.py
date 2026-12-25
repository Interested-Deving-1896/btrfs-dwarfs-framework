"""Tests for the read-only Anacron CVE package inventory."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-anacron-cve-audit.py"
SPEC = importlib.util.spec_from_file_location("bdfs_anacron_cve_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class AnacronAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "var/lib/dpkg").mkdir(parents=True)

    def query_result(self, version):
        return subprocess.CompletedProcess(
            args=["dpkg-query"], returncode=0,
            stdout=f"installed\t{version}\n", stderr=""
        )

    def compare_side_effect(self, outcomes):
        def run(args, **kwargs):
            if args[0] == "dpkg-query":
                return self.query_result(outcomes["version"])
            left, op, right = args[2], args[3], args[4]
            return subprocess.CompletedProcess(
                args=args, returncode=0 if outcomes[(left, op, right)] else 1,
                stdout="", stderr=""
            )
        return run

    def test_ubuntu_2610_version_is_flagged_potentially_affected(self):
        outcomes = {
            "version": "2.3-50ubuntu1",
            ("2.3-50ubuntu1", "ge", "2.3-53.1"): False,
            ("2.3-50ubuntu1", "ge", "2.3-46"): True,
            ("2.3-50ubuntu1", "le", "2.3-53"): True,
        }
        with patch.object(MODULE.subprocess, "run", side_effect=self.compare_side_effect(outcomes)):
            result = MODULE.audit(self.root)
        self.assertEqual(result["status"], "potentially_affected")
        self.assertEqual(result["version"], "2.3-50ubuntu1")

    def test_fixed_upstream_version_is_classified_fixed(self):
        outcomes = {
            "version": "2.3-53.1",
            ("2.3-53.1", "ge", "2.3-53.1"): True,
        }
        with patch.object(MODULE.subprocess, "run", side_effect=self.compare_side_effect(outcomes)):
            result = MODULE.audit(self.root)
        self.assertEqual(result["status"], "fixed_by_upstream_version")

    def test_pre_introduction_version_is_outside_range(self):
        outcomes = {
            "version": "2.3-43",
            ("2.3-43", "ge", "2.3-53.1"): False,
            ("2.3-43", "ge", "2.3-46"): False,
            ("2.3-43", "lt", "2.3-46"): True,
        }
        with patch.object(MODULE.subprocess, "run", side_effect=self.compare_side_effect(outcomes)):
            result = MODULE.audit(self.root)
        self.assertEqual(result["status"], "outside_affected_range")

    def test_missing_package_is_not_installed(self):
        def run(args, **kwargs):
            return subprocess.CompletedProcess(args=args, returncode=1, stdout="", stderr="dpkg-query: no packages found matching anacron")
        with patch.object(MODULE.subprocess, "run", side_effect=run):
            result = MODULE.audit(self.root)
        self.assertEqual(result["status"], "not_installed")

    def test_missing_dpkg_database_fails_closed(self):
        result = MODULE.audit(self.root / "missing")
        self.assertEqual(result["status"], "unknown")

    def test_does_not_mutate_target_root(self):
        before = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*"))
        with patch.object(MODULE.subprocess, "run", side_effect=FileNotFoundError("dpkg-query missing")):
            MODULE.audit(self.root)
        after = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*"))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
