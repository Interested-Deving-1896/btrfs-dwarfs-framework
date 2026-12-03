# SPDX-License-Identifier: MIT
"""Contract tests for the optional KDE Framework Integration source lock."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "integrations" / "frameworkintegration" / "source.lock.json"


class FrameworkIntegrationSourceLockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.lock = json.loads(LOCK.read_text(encoding="utf-8"))

    def test_source_lock_has_supported_schema_version(self) -> None:
        self.assertEqual(self.lock["schema_version"], 1)
        self.assertEqual(self.lock["name"], "kde-frameworkintegration")
        self.assertEqual(self.lock["kind"], "upstream-build-integration")

    def test_source_is_pinned_to_canonical_kde_upstream(self) -> None:
        upstream = self.lock["upstream"]
        self.assertEqual(
            upstream["repository"], "https://github.com/KDE/frameworkintegration"
        )
        self.assertRegex(upstream["commit"], re.compile(r"^[0-9a-f]{40}$"))
        self.assertEqual(upstream["version"], "6.33.0")

    def test_downstream_fork_is_not_mistaken_for_canonical_source(self) -> None:
        fork = self.lock["user_fork"]
        self.assertEqual(
            fork["repository"],
            "https://github.com/Interested-Deving-1896/frameworkintegration",
        )
        self.assertEqual(fork["status"], "behind-upstream-at-review")
        self.assertIn("Do not use", fork["policy"])

    def test_desktop_integration_is_opt_in_and_not_a_core_dependency(self) -> None:
        target = self.lock["target"]
        self.assertFalse(target["default_enabled"])
        self.assertFalse(target["runtime_required_for_bdfs_core"])
        self.assertEqual(target["operating_system"], "Linux")

    def test_source_pin_does_not_claim_build_or_runtime_qualification(self) -> None:
        qualification = self.lock["qualification"]
        self.assertEqual(qualification["status"], "source-pinned-only")
        for gate in (
            "build_verified",
            "package_verified",
            "runtime_verified",
            "security_reviewed",
            "operator_authorized",
        ):
            self.assertFalse(qualification[gate], gate)

    def test_license_metadata_requires_per_file_review(self) -> None:
        license_data = self.lock["license"]
        self.assertTrue(license_data["review_required"])
        self.assertIn("per-file", license_data["policy"])
        self.assertIn("LGPL-2.0-or-later", license_data["observed_license_files"])


if __name__ == "__main__":
    unittest.main()
