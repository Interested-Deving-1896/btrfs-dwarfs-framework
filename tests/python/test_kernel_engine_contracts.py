"""Schema regression tests for the BDFS LKFM and Ageless contracts."""
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = ROOT / "schemas" / "bdfs"


def load_schema(name):
    return json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))


class KernelEngineContractSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lkfm_schema = load_schema("lkfm-engine-capabilities.schema.json")
        cls.ageless_schema = load_schema("ageless-system-profile.schema.json")
        Draft202012Validator.check_schema(cls.lkfm_schema)
        Draft202012Validator.check_schema(cls.ageless_schema)

    def test_lkfm_contract_accepts_read_only_planned_engine(self):
        document = {
            "schema_version": "1.0",
            "engine_id": "lkfm",
            "engine_kind": "kernel-based",
            "contract_version": "0.1.0",
            "lifecycle_state": "planned",
            "capabilities": ["kernel-inventory", "build-planning"],
            "operations": [
                {"id": "inspect", "side_effect_class": "read-only", "available": True},
                {"id": "plan", "side_effect_class": "read-only", "available": True},
            ],
            "security_policy": {
                "dry_run_default": True,
                "fail_closed_on_missing_evidence": True,
                "production_promotion_requires_assessment": True,
                "protect_running_kernel": True,
                "no_implicit_reboot": True,
                "no_implicit_bootloader_or_firmware_write": True,
            },
            "provenance": {
                "source_repositories": [
                    {
                        "component": "lkf",
                        "repository": "https://github.com/Interested-Deving-1896/lkf",
                        "revision": "0123456789abcdef0123456789abcdef01234567",
                    }
                ],
                "component_licensing": [
                    {
                        "component": "lkf",
                        "declared_license": "GPL-2.0-only",
                        "license_review_state": "preserved-separately",
                    }
                ],
            },
        }
        Draft202012Validator(self.lkfm_schema).validate(document)

    def test_lkfm_contract_rejects_unsafe_policy_override(self):
        document = {
            "schema_version": "1.0",
            "engine_id": "lkfm",
            "engine_kind": "kernel-based",
            "contract_version": "0.1.0",
            "lifecycle_state": "planned",
            "capabilities": [],
            "operations": [],
            "security_policy": {
                "dry_run_default": False,
                "fail_closed_on_missing_evidence": True,
                "production_promotion_requires_assessment": True,
                "protect_running_kernel": True,
                "no_implicit_reboot": True,
                "no_implicit_bootloader_or_firmware_write": True,
            },
            "provenance": {
                "source_repositories": [
                    {
                        "component": "lkf",
                        "repository": "https://github.com/Interested-Deving-1896/lkf",
                        "revision": "0123456789abcdef0123456789abcdef01234567",
                    }
                ],
                "component_licensing": [
                    {
                        "component": "lkf",
                        "declared_license": "GPL-2.0-only",
                        "license_review_state": "preserved-separately",
                    }
                ],
            },
        }
        with self.assertRaises(ValidationError):
            Draft202012Validator(self.lkfm_schema).validate(document)

    def test_ageless_profile_requires_debian_kernel_lineage(self):
        document = {
            "schema_version": "1.0",
            "profile_id": "agelesslinux",
            "profile_state": "candidate",
            "upstream": {
                "organization": "https://github.com/agelesslinux",
                "distribution": "https://github.com/agelesslinux/agelesslinux",
                "website": "https://agelesslinux.github.io/",
                "website_content": "https://github.com/agelesslinux/agelesslinux.org",
                "store": "https://github.com/agelesslinux/store.agelesslinux.org",
                "account_forks": [
                    "https://github.com/Interested-Deving-1896/agelesslinux"
                ],
            },
            "base_system": {
                "distribution": "debian",
                "release": "bookworm",
                "release_evidence": "https://www.debian.org/releases/bookworm/",
                "architecture": ["amd64"],
            },
            "kernel_lineage": {
                "source_of_truth": "selected-debian-base",
                "independent_ageless_kernel_line": False,
            },
            "conversion": {
                "tool_repository": "https://github.com/agelesslinux/agelesslinux",
                "script_path": "become-ageless.sh",
                "revision": "0123456789abcdef0123456789abcdef01234567",
                "sha256": "a" * 64,
                "audit_state": "not-reviewed",
            },
            "execution_policy": {
                "mode": "inspect-only",
                "host_execution_allowed": False,
                "production_migration_allowed": False,
            },
        }
        Draft202012Validator(self.ageless_schema).validate(document)

    def test_ageless_profile_rejects_independent_kernel_claim(self):
        document = {
            "schema_version": "1.0",
            "profile_id": "agelesslinux",
            "profile_state": "candidate",
            "upstream": {
                "organization": "https://github.com/agelesslinux",
                "distribution": "https://github.com/agelesslinux/agelesslinux",
                "website": "https://agelesslinux.github.io/",
                "website_content": "https://github.com/agelesslinux/agelesslinux.org",
                "store": "https://github.com/agelesslinux/store.agelesslinux.org",
            },
            "base_system": {
                "distribution": "debian",
                "release": "bookworm",
                "release_evidence": "https://www.debian.org/releases/bookworm/",
            },
            "kernel_lineage": {
                "source_of_truth": "selected-debian-base",
                "independent_ageless_kernel_line": True,
            },
            "conversion": {
                "tool_repository": "https://github.com/agelesslinux/agelesslinux",
                "script_path": "become-ageless.sh",
                "revision": "0123456789abcdef0123456789abcdef01234567",
                "sha256": "a" * 64,
                "audit_state": "not-reviewed",
            },
            "execution_policy": {
                "mode": "inspect-only",
                "host_execution_allowed": False,
                "production_migration_allowed": False,
            },
        }
        with self.assertRaises(ValidationError):
            Draft202012Validator(self.ageless_schema).validate(document)


if __name__ == "__main__":
    unittest.main()
