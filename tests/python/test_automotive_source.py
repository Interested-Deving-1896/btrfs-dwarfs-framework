# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline tests for the BDFS automotive GitHub and Gerrit metadata adapters."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "integrations/automotive-grade/schemas/source-record.schema.json"
FIXTURE_PATH = ROOT / "integrations/automotive-grade/fixtures/agl-gerrit-source.example.json"
ADAPTER_PATH = ROOT / "scripts/bdfs-automotive-source.py"
SPEC = importlib.util.spec_from_file_location("bdfs_automotive_source", ADAPTER_PATH)
assert SPEC and SPEC.loader
ADAPTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ADAPTER)

OBSERVED_AT = "2026-12-21T00:00:00Z"
LICENSE = {
    "license_expression": "NOASSERTION",
    "license_evidence_url": "https://example.invalid/license-evidence",
    "redistribution_review": "not_reviewed",
    "observed_at": OBSERVED_AT,
}


def sample_change() -> dict:
    return {
        "_number": 12345,
        "project": "AGL/example-project",
        "branch": "main",
        "current_revision": "0123456789abcdef0123456789abcdef01234567",
        "status": "NEW",
        "work_in_progress": False,
    }


def sample_github_repository() -> dict:
    return {
        "full_name": "automotive-grade-linux/meta-agl",
        "html_url": "https://github.com/automotive-grade-linux/meta-agl",
        "default_branch": "trout-sodev",
    }


class AutomotiveSourceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.validator = Draft202012Validator(schema, format_checker=FormatChecker())

    def test_synthetic_fixture_validates(self) -> None:
        fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(list(self.validator.iter_errors(fixture)), [])

    def test_gerrit_metadata_converts_to_valid_fail_closed_record(self) -> None:
        record = ADAPTER.build_source_record(
            sample_change(), base_url="https://gerrit.automotivelinux.org/gerrit", **LICENSE
        )
        self.assertEqual(list(self.validator.iter_errors(record)), [])
        self.assertEqual(record["trust"], {
            "classification": "untrusted", "execution_allowed": False
        })
        self.assertEqual(record["revision_kind"], "gerrit_patchset")
        self.assertTrue(record["canonical_url"].startswith(
            "https://gerrit.automotivelinux.org/gerrit/c/"
        ))

    def test_github_repository_metadata_requires_and_pins_commit(self) -> None:
        record = ADAPTER.build_github_source_record(
            sample_github_repository(),
            revision="abcdef0123456789abcdef0123456789abcdef01",
            **LICENSE,
        )
        self.assertEqual(list(self.validator.iter_errors(record)), [])
        self.assertEqual(record["provider"], "github")
        self.assertEqual(record["branch"], "trout-sodev")
        self.assertEqual(record["revision_kind"], "git_commit")
        self.assertFalse(record["trust"]["execution_allowed"])

    def test_github_repository_rejects_non_github_canonical_url(self) -> None:
        repository = sample_github_repository()
        repository["html_url"] = "https://attacker.invalid/automotive-grade-linux/meta-agl"
        with self.assertRaisesRegex(ValueError, "canonical URL"):
            ADAPTER.build_github_source_record(
                repository, revision="abcdef0123456789abcdef0123456789abcdef01", **LICENSE
            )

    def test_github_repository_url_must_match_repository_identity(self) -> None:
        repository = sample_github_repository()
        repository["html_url"] = "https://github.com/attacker/other-repo"
        with self.assertRaisesRegex(ValueError, "canonical URL"):
            ADAPTER.build_github_source_record(
                repository, revision="abcdef0123456789abcdef0123456789abcdef01", **LICENSE
            )

    def test_work_in_progress_is_not_mislabeled_open(self) -> None:
        change = sample_change()
        change["work_in_progress"] = True
        record = ADAPTER.build_source_record(
            change, base_url="https://gerrit.automotivelinux.org/gerrit", **LICENSE
        )
        self.assertEqual(record["review_state"], "work_in_progress")

    def test_invalid_revision_is_rejected(self) -> None:
        change = sample_change()
        change["current_revision"] = "main"
        with self.assertRaisesRegex(ValueError, "full 40- to 64-character"):
            ADAPTER.build_source_record(
                change, base_url="https://gerrit.automotivelinux.org/gerrit", **LICENSE
            )

    def test_license_evidence_is_never_inferred(self) -> None:
        license_data = dict(LICENSE)
        license_data["license_evidence_url"] = "http://insecure.example/license"
        with self.assertRaisesRegex(ValueError, "license evidence URL"):
            ADAPTER.build_source_record(
                sample_change(), base_url="https://gerrit.automotivelinux.org/gerrit", **license_data
            )

    def test_malformed_observation_time_is_rejected(self) -> None:
        license_data = dict(LICENSE)
        license_data["observed_at"] = "not-a-time"
        with self.assertRaisesRegex(ValueError, "RFC 3339"):
            ADAPTER.build_source_record(
                sample_change(), base_url="https://gerrit.automotivelinux.org/gerrit", **license_data
            )

    def test_query_response_xssi_prefix_and_selection(self) -> None:
        payload = [sample_change()]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "gerrit.json"
            path.write_text(")]}'\n" + json.dumps(payload), encoding="utf-8")
            parsed = ADAPTER.load_provider_response(path)
        selected = ADAPTER.select_change(parsed, 12345)
        self.assertEqual(selected["project"], "AGL/example-project")

    def test_multiple_changes_require_explicit_selection(self) -> None:
        with self.assertRaisesRegex(ValueError, "exactly one"):
            ADAPTER.select_change([sample_change(), {**sample_change(), "_number": 12346}], None)

    def test_schema_rejects_execution_authorization(self) -> None:
        fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        fixture["trust"]["execution_allowed"] = True
        self.assertTrue(list(self.validator.iter_errors(fixture)))

    def test_schema_rejects_unknown_fields(self) -> None:
        fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        fixture["unexpected"] = "must fail closed"
        self.assertTrue(list(self.validator.iter_errors(fixture)))


if __name__ == "__main__":
    unittest.main()
