#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Render a deterministic report from newline-delimited GitLab project pages."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from typing import Any

def format_bytes(value: int) -> str:
    if value >= 1_073_741_824:
        return f"{value / 1_073_741_824:.1f}G"
    if value >= 1_048_576:
        return f"{value / 1_048_576:.1f}M"
    if value >= 1_024:
        return f"{value / 1_024:.1f}K"
    return f"{value}B"

def load_projects(path: Path) -> list[dict[str, Any]]:
    projects: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            page = json.loads(line)
            if not isinstance(page, list):
                raise ValueError(f"page {line_number} must be a JSON array")
            if any(not isinstance(project, dict) for project in page):
                raise ValueError(f"page {line_number} contains a non-object project")
            projects.extend(page)
    return projects

def render(projects: list[dict[str, Any]]) -> str:
    projects.sort(key=lambda p: p.get("statistics", {}).get("repository_size", 0), reverse=True)
    lines = [
        f"Total projects found: {len(projects)}",
        "",
        f"{'Project':<70} {'Repo':>10} {'LFS':>10} {'Artifacts':>10} {'Total':>10}",
        "-" * 115,
    ]
    totals = [0, 0, 0, 0]
    for project in projects:
        stats = project.get("statistics", {})
        repo = stats.get("repository_size", 0)
        lfs = stats.get("lfs_objects_size", 0)
        artifacts = stats.get("job_artifacts_size", 0)
        total = stats.get("storage_size", 0)
        if total == 0:
            continue
        name = project.get("path_with_namespace", project.get("name", "?"))
        if len(name) > 68:
            name = name[:65] + "..."
        lines.append(f"{name:<70} {format_bytes(repo):>10} {format_bytes(lfs):>10} {format_bytes(artifacts):>10} {format_bytes(total):>10}")
        totals = [old + new for old, new in zip(totals, [repo, lfs, artifacts, total])]
    lines.extend([
        "-" * 115,
        f"{'TOTAL':<70} {format_bytes(totals[0]):>10} {format_bytes(totals[1]):>10} {format_bytes(totals[2]):>10} {format_bytes(totals[3]):>10}",
    ])
    return "\n".join(lines)

def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {Path(sys.argv[0]).name} PAGES_FILE", file=sys.stderr)
        return 2
    try:
        print(render(load_projects(Path(sys.argv[1]))))
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
