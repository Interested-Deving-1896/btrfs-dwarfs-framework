import base64
import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from validate_agentshield_report import (  # noqa: E402
    classify_report,
    is_verified_npm_integrity_false_positive,
)


def finding(line: int, digest: str, **overrides):
    item = {
        "severity": "critical",
        "category": "secrets",
        "title": "Hardcoded Azure storage account key",
        "file": "package-lock.json",
        "line": line,
        "fix": {"before": digest},
    }
    item.update(overrides)
    return item


class AgentShieldReportTests(unittest.TestCase):
    def setUp(self):
        self.digest = base64.b64encode(hashlib.sha512(b"npm integrity fixture").digest()).decode()
        self.lockfile = f'{{\n  "packages": {{}},\n  "integrity": "sha512-{self.digest}"\n}}'

    def test_exact_sha512_integrity_match_is_suppressed(self):
        report = {"findings": [finding(3, self.digest)], "summary": {"filesScanned": 1, "totalFindings": 1}}
        result = classify_report(report, self.lockfile)
        self.assertEqual(len(result["verified_npm_integrity_false_positives"]), 1)
        self.assertEqual(result["unresolved_critical"], [])

    def test_digest_mismatch_remains_critical(self):
        report = {"findings": [finding(3, "A" * 88)], "summary": {"filesScanned": 1, "totalFindings": 1}}
        result = classify_report(report, self.lockfile)
        self.assertEqual(result["verified_npm_integrity_false_positives"], [])
        self.assertEqual(len(result["unresolved_critical"]), 1)

    def test_non_integrity_line_remains_critical(self):
        report = {"findings": [finding(2, self.digest)], "summary": {"filesScanned": 1, "totalFindings": 1}}
        result = classify_report(report, self.lockfile)
        self.assertEqual(result["verified_npm_integrity_false_positives"], [])
        self.assertEqual(len(result["unresolved_critical"]), 1)

    def test_other_file_or_finding_type_is_never_suppressed(self):
        for overrides in (
            {"file": "src/config.ts"},
            {"title": "Hardcoded API token"},
            {"category": "permissions"},
            {"severity": "high"},
        ):
            with self.subTest(overrides=overrides):
                self.assertFalse(
                    is_verified_npm_integrity_false_positive(
                        finding(3, self.digest, **overrides),
                        self.lockfile.splitlines(),
                    )
                )

    def test_malformed_report_is_rejected(self):
        with self.assertRaises(ValueError):
            classify_report({"findings": {}, "summary": {"filesScanned": 1, "totalFindings": 0}}, self.lockfile)

    def test_inconsistent_summary_is_rejected(self):
        with self.assertRaises(ValueError):
            classify_report(
                {"findings": [], "summary": {"filesScanned": 1, "totalFindings": 1}},
                self.lockfile,
            )


if __name__ == "__main__":
    unittest.main()
