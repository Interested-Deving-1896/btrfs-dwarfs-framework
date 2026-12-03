"""Regression tests for the disabled raw-token rotation entry points."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/rotate-token.yml"
SCRIPT = ROOT / "scripts/rotate-token.sh"


class CredentialRotationGuardTests(unittest.TestCase):
    def test_workflow_has_no_raw_credential_input_or_secret_access(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("secure-handoff-required:", workflow)
        self.assertIn("exit 1", workflow)
        self.assertNotIn("token_value:", workflow)
        self.assertNotIn("token_value:", workflow)
        self.assertNotIn("    inputs:", workflow)
        self.assertNotIn("secrets.", workflow)
        self.assertNotIn("scripts/rotate-token.sh", workflow)
        self.assertNotIn("gh secret set", workflow)

    def test_standalone_script_is_inert_and_does_not_reference_secrets(self):
        script = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("Credential rotation is disabled", script)
        self.assertIn("exit 1", script)
        for forbidden in ("GH_TOKEN", "GITHUB_TOKEN",
                          "curl ", "gh secret set", "Authorization:", "git push"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, script)

    def test_guard_exits_nonzero_without_exposing_environment_values(self):
        marker = "TEST_ONLY_DUMMY_CREDENTIAL_MUST_NOT_APPEAR"
        env = dict(os.environ)
        env.update({"TOKEN_VALUE": marker, "GH_TOKEN": marker, "GITLAB_TOKEN": marker})
        result = subprocess.run(["bash", str(SCRIPT)], env=env, text=True,
                                capture_output=True, check=False, timeout=5)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn(marker, result.stdout)
        self.assertNotIn(marker, result.stderr)


if __name__ == "__main__":
    unittest.main()
