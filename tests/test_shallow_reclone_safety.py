#!/usr/bin/env python3
"""Static safety regression tests for the destructive shallow-reclone path."""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/shallow-reclone-chromium.yml").read_text()
HELPER = (ROOT / "scripts/shallow-reclone-gl.sh").read_text()


class ShallowRecloneSafetyTests(unittest.TestCase):
    def test_dry_run_is_the_default(self):
        self.assertIn("default: true\n        type: boolean", WORKFLOW)

    def test_mutation_requires_typed_confirmation(self):
        self.assertIn("confirm_destructive_reclone:", WORKFLOW)
        self.assertIn('!= "REPLACE_MIRROR_HISTORY"', WORKFLOW)
        self.assertIn("inputs.confirm_destructive_reclone == 'REPLACE_MIRROR_HISTORY'", WORKFLOW)

    def test_helper_independently_requires_authorization(self):
        self.assertIn('"${AUTHORIZE_DESTRUCTIVE_RECLONE:-}" != "REPLACE_MIRROR_HISTORY"', HELPER)
        self.assertIn("exit 64", HELPER)

    def test_git_operations_fail_closed(self):
        self.assertIn("git clone --bare", HELPER)
        self.assertIn("git -C", HELPER)
        self.assertNotIn("|| true", HELPER)
        self.assertNotIn("|| :", HELPER)

    def test_read_only_api_failures_are_not_reported_as_missing_projects(self):
        self.assertNotIn("|| echo '{}'", WORKFLOW)

    def test_housekeeping_is_not_an_automatic_side_effect(self):
        self.assertNotIn("-X POST", HELPER)
        self.assertIn("housekeeping is intentionally not triggered automatically", HELPER)

    def test_gitlab_token_is_step_scoped_not_job_scoped(self):
        job_env = WORKFLOW.split("jobs:", 1)[1].split("steps:", 1)[0]
        self.assertNotIn("GITLAB_TOKEN:", job_env)
        self.assertEqual(WORKFLOW.count("GITLAB_TOKEN:"), 3)


if __name__ == "__main__":
    unittest.main()
