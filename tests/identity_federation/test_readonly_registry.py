# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline tests for the BDFS read-only identity registry and planner."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "tools/identity/bdfs_identity.py"
SPEC = importlib.util.spec_from_file_location("bdfs_identity", MODULE_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def fixture_registry():
    return {
        "schemaVersion": "1.0.0",
        "authorityId": "bdfs-identity-authority",
        "revision": 1,
        "principals": [{
            "schemaVersion": "1.0.0",
            "principalId": "7f7e2a30-71b4-4cc7-9d5c-5b7b80d0bfc3",
            "revision": 1,
            "displayName": "Example User",
            "accountState": "active",
            "attributes": {"preferredUsername": "example"},
            "mappings": [{
                "targetId": "fixture-host",
                "platform": "linux",
                "nativeAccountId": "example",
                "uid": 1001,
                "gid": 1001,
                "homePath": "/home/example",
                "mappingState": "planned"
            }],
            "provenance": {
                "authorityId": "bdfs-identity-authority",
                "sourceRevision": "test-fixture",
                "observedAt": "2026-12-21T00:00:00Z"
            }
        }]
    }


class ReadOnlyIdentityTests(unittest.TestCase):
    def test_registry_fixture_validates(self):
        self.assertEqual(MODULE.validate_registry(fixture_registry()), [])

    def test_credential_fields_are_rejected(self):
        registry = fixture_registry()
        registry["principals"][0]["passwordHash"] = "must-not-be-stored"
        self.assertTrue(MODULE.validate_registry(registry))

    def test_explicit_passwd_group_inputs_are_parsed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            passwd = root / "passwd"
            group = root / "group"
            passwd.write_text("example:x:1001:1001:Example:/home/example:/bin/bash\n", encoding="utf-8")
            group.write_text("users:x:1001:example\n", encoding="utf-8")
            observation = MODULE.parse_linux_accounts(passwd, group, "fixture-host")
        self.assertEqual(observation["accounts"][0]["nativeAccountId"], "example")
        self.assertEqual(observation["accounts"][0]["supplementaryGroups"], ["users"])

    def test_plan_matches_only_explicit_mapping_and_is_read_only(self):
        observation = {
            "schemaVersion": "1.0.0",
            "targetId": "fixture-host",
            "accounts": [{
                "targetId": "fixture-host",
                "platform": "linux",
                "nativeAccountId": "example",
                "uid": 1001,
                "gid": 1001,
                "homePath": "/home/example"
            }]
        }
        result = MODULE.build_plan(fixture_registry(), observation)
        self.assertEqual(result["accountResults"][0]["status"], "matched")
        self.assertFalse(result["writesPerformed"])
        self.assertFalse(result["identityInference"])

    def test_unmapped_account_is_never_guessed(self):
        observation = {
            "schemaVersion": "1.0.0",
            "targetId": "fixture-host",
            "accounts": [{
                "targetId": "fixture-host",
                "platform": "linux",
                "nativeAccountId": "other",
                "uid": 1002,
                "gid": 1002,
                "homePath": "/home/other"
            }]
        }
        result = MODULE.build_plan(fixture_registry(), observation)
        self.assertEqual(result["accountResults"][0]["status"], "unmapped")
        self.assertIsNone(result["accountResults"][0]["principalId"])

    def test_duplicate_uid_is_reported_as_collision(self):
        observation = {
            "schemaVersion": "1.0.0",
            "targetId": "fixture-host",
            "accounts": [
                {"targetId": "fixture-host", "platform": "linux", "nativeAccountId": "example", "uid": 1001, "gid": 1001},
                {"targetId": "fixture-host", "platform": "linux", "nativeAccountId": "other", "uid": 1001, "gid": 1002}
            ]
        }
        result = MODULE.build_plan(fixture_registry(), observation)
        self.assertEqual(result["accountResults"][0]["status"], "collision")
        self.assertEqual(result["accountResults"][1]["status"], "collision")


if __name__ == "__main__":
    unittest.main()
