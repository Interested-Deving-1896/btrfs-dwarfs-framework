# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "render-gitlab-storage-pages.py"
SPEC = importlib.util.spec_from_file_location("render_gitlab_storage_pages", SCRIPT)
assert SPEC and SPEC.loader
REPORT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REPORT)

class GitLabStorageReportTests(unittest.TestCase):
    def test_merges_pages_and_sorts_by_repository_size(self) -> None:
        pages = [
            [
                {"path_with_namespace": "group/small", "statistics": {
                    "repository_size": 1024, "lfs_objects_size": 0,
                    "job_artifacts_size": 0, "storage_size": 1024,
                }},
                {"path_with_namespace": "group/large", "statistics": {
                    "repository_size": 2048, "lfs_objects_size": 1024,
                    "job_artifacts_size": 0, "storage_size": 3072,
                }},
            ],
            [{"path_with_namespace": "group/empty", "statistics": {
                "repository_size": 0, "lfs_objects_size": 0,
                "job_artifacts_size": 0, "storage_size": 0,
            }}],
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pages.jsonl"
            path.write_text("".join(json.dumps(page) + "\n" for page in pages), encoding="utf-8")
            projects = REPORT.load_projects(path)
        output = REPORT.render(projects)
        self.assertIn("Total projects found: 3", output)
        self.assertLess(output.index("group/large"), output.index("group/small"))
        self.assertNotIn("group/empty", output)
        self.assertIn("TOTAL", output)
        self.assertIn("3.0K", output)

    def test_rejects_non_array_page(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pages.jsonl"
            path.write_text('{"not":"an array"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                REPORT.load_projects(path)

if __name__ == "__main__":
    unittest.main()
