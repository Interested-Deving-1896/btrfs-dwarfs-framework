#!/usr/bin/env python3
"""Build a deterministic, read-only inventory of tracked README.md files.

The scanner uses `git ls-files -z`, so generated and untracked files are not
included. It never follows symlinks and never modifies repository content.
Only the two explicitly requested output files are written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def tracked_readmes(root: Path) -> list[dict[str, Any]]:
    """Return metadata for tracked README.md files beneath *root*."""
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    entries: list[dict[str, Any]] = []
    for raw_path in result.stdout.split(b"\0"):
        if not raw_path:
            continue
        relative = os.fsdecode(raw_path)
        if Path(relative).name.casefold() != "readme.md":
            continue
        path = root / relative
        try:
            metadata = path.lstat()
            if not path.is_relative_to(root) or not path.is_file() or path.is_symlink():
                continue
            content = path.read_bytes()
        except (OSError, ValueError):
            continue
        entries.append(
            {
                "path": relative.replace(os.sep, "/"),
                "size_bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
                "ai_sections": content.count(b"<!-- AI:start:"),
                "human_sections": content.count(b"<!-- HUMAN:start -->"),
            }
        )
    return sorted(entries, key=lambda item: item["path"].casefold())


def build_inventory(root: Path) -> dict[str, Any]:
    readmes = tracked_readmes(root)
    return {
        "schema_version": 1,
        "repository_root": ".",
        "readme_count": len(readmes),
        "readmes": readmes,
    }


def markdown_report(inventory: dict[str, Any]) -> str:
    lines = [
        "# README fleet inventory",
        "",
        f"Tracked README.md files: **{inventory['readme_count']}**",
        "",
        "| Path | Size (bytes) | SHA-256 | AI sections | Human sections |",
        "|---|---:|---|---:|---:|",
    ]
    for item in inventory["readmes"]:
        path = item["path"].replace("|", "\\|")
        lines.append(
            f"| `{path}` | {item['size_bytes']} | "
            f"`{item['sha256']}` | {item['ai_sections']} | "
            f"{item['human_sections']} |"
        )
    if not inventory["readmes"]:
        lines.append("| _No tracked README.md files found_ | 0 | — | 0 | 0 |")
    return "\n".join(lines) + "\n"


def write_output(path: Path, content: str) -> None:
    """Atomically write one explicitly requested report file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="\n",
            dir=path.parent, prefix=f".{path.name}.", delete=False
        ) as stream:
            temporary_name = stream.name
            stream.write(content)
        os.replace(temporary_name, path)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-markdown", type=Path, required=True)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if not (root / ".git").exists():
        parser.error(f"{root} is not a Git working tree")
    try:
        inventory = build_inventory(root)
        write_output(
            args.output_json,
            json.dumps(inventory, indent=2, sort_keys=True) + "\n",
        )
        write_output(args.output_markdown, markdown_report(inventory))
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"readme-fleet-inventory: {error}", file=sys.stderr)
        return 1
    print(f"Inventoried {inventory['readme_count']} tracked README.md file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
