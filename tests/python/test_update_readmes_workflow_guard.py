# SPDX-License-Identifier: GPL-2.0-or-later
"""Guard against feature-branch README updater writes to the default branch."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "update-readmes.yml"


class UpdateReadmesWorkflowGuardTests(unittest.TestCase):
    def test_push_trigger_is_limited_to_the_default_branch(self):
        content = WORKFLOW.read_text(encoding="utf-8")
        guard = next(
            line.strip()
            for line in content.splitlines()
            if line.strip().startswith("if: github.event_name")
        )
        self.assertIn("github.event_name != 'push'", guard)
        self.assertIn("github.repository_owner == 'Interested-Deving-1896'", guard)
        self.assertIn(
            "github.ref == format('refs/heads/{0}', github.event.repository.default_branch)",
            guard,
        )


if __name__ == "__main__":
    unittest.main()
