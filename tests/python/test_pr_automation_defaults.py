# SPDX-License-Identifier: GPL-2.0-or-later
"""Regression tests for shell-safe PR automation JSON defaults."""
from __future__ import annotations

import json
import os
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "scripts" / "pr-automation-defaults.sh"
NAMES = (
    "REVIEWERS_MAP",
    "TEAM_REVIEWERS",
    "AUTO_MERGE_PATTERNS",
    "LABEL_MAP",
    "FLAG_PATTERNS",
    "SIZE_THRESHOLDS",
    "DRY_RUN",
    "SYNC_TOKEN",
)


class PrAutomationDefaultsTests(unittest.TestCase):
    def load_defaults(self, overrides: dict[str, str] | None = None) -> dict[str, str]:
        self.assertTrue(HELPER.is_file(), f"missing defaults helper: {HELPER}")
        env = os.environ.copy()
        for name in NAMES:
            env.pop(name, None)
        env.update(overrides or {})
        command = (
            'source "$1"; '
            + "; ".join(f'printf "%s\\n" "${name}"' for name in NAMES)
        )
        result = subprocess.run(
            ["bash", "-c", command, "pr-automation-defaults-test", str(HELPER)],
            check=True,
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual("", result.stderr, f"helper source failed: {HELPER}")
        values = result.stdout.splitlines()
        self.assertEqual(len(NAMES), len(values), f"unexpected helper output: {result.stdout!r}")
        return dict(zip(NAMES, values, strict=True))

    def test_all_default_json_values_parse(self) -> None:
        values = self.load_defaults()
        for name in (
            "REVIEWERS_MAP",
            "TEAM_REVIEWERS",
            "AUTO_MERGE_PATTERNS",
            "LABEL_MAP",
            "FLAG_PATTERNS",
            "SIZE_THRESHOLDS",
        ):
            with self.subTest(name=name):
                json.loads(values[name])
        self.assertEqual({}, json.loads(values["REVIEWERS_MAP"]))
        self.assertEqual({}, json.loads(values["TEAM_REVIEWERS"]))
        self.assertEqual({"xs": 10, "s": 50, "m": 200, "l": 500},
                         json.loads(values["SIZE_THRESHOLDS"]))
        auto_merge = json.loads(values["AUTO_MERGE_PATTERNS"])
        self.assertTrue(any(re.search(pattern, "README.md") for pattern in auto_merge))
        label_map = json.loads(values["LABEL_MAP"])
        self.assertIn(r"\.md$", label_map)
        flag_patterns = json.loads(values["FLAG_PATTERNS"])
        self.assertTrue(re.search(flag_patterns[0], ("pass" + "word = fixture")))
        self.assertEqual("false", values["DRY_RUN"])
        self.assertEqual("", values["SYNC_TOKEN"])

    def test_explicit_environment_json_is_preserved(self) -> None:
        supplied = {
            "REVIEWERS_MAP": '{"scripts/":["reviewer"]}',
            "TEAM_REVIEWERS": '{"docs/":["team"]}',
            "SIZE_THRESHOLDS": '{"xs":1,"s":2,"m":3,"l":4}',
            "DRY_RUN": "true",
            "SYNC_TOKEN": "fixture-token",
        }
        values = self.load_defaults(supplied)
        for name, value in supplied.items():
            self.assertEqual(value, values[name])
        self.assertEqual(["reviewer"],
                         json.loads(values["REVIEWERS_MAP"])["scripts/"])


if __name__ == "__main__":
    unittest.main()
