#!/usr/bin/env python3
"""Read-only BDFS gitlink evidence exporter for the FSA version-pin contract.

Reads .gitmodules and the already-recorded tree at HEAD. It never initializes,
updates, fetches, checks out, or changes a submodule.
"""
from __future__ import annotations
import argparse
import configparser
import json
import subprocess
import sys
from pathlib import Path

FORMAT = "bdfs.gitlink-evidence/v1"

def parse_gitmodules(text):
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    try:
        parser.read_string(text)
    except configparser.Error as exc:
        raise ValueError(f"invalid .gitmodules: {exc}") from exc
    entries = []
    for section in parser.sections():
        if not section.startswith('submodule "'):
            continue
        path = parser.get(section, "path", fallback="").strip()
        url = parser.get(section, "url", fallback="").strip()
        if not path or not url:
            raise ValueError(f"{section} must declare non-empty path and url")
        entries.append({"name": section[len('submodule "'):-1],
                        "path": path, "url": url})
    paths = [entry["path"] for entry in entries]
    if len(paths) != len(set(paths)):
        raise ValueError("duplicate submodule path in .gitmodules")
    return sorted(entries, key=lambda item: item["path"])

def parse_gitlinks(text):
    links = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            metadata, path = line.split("\t", 1)
            mode, object_type, sha = metadata.split()
        except ValueError as exc:
            raise ValueError(f"invalid git ls-tree record: {line!r}") from exc
        if mode == "160000" and object_type == "commit":
            links[path] = sha
    return links

def build_evidence(gitmodules_text, gitlinks_text, revision):
    declared = parse_gitmodules(gitmodules_text)
    links = parse_gitlinks(gitlinks_text)
    records = []
    declared_paths = {entry["path"] for entry in declared}
    for entry in declared:
        sha = links.get(entry["path"])
        records.append({
            **entry,
            "repository_revision": revision,
            "gitlink_commit": sha,
            "status": "pinned" if sha else "missing_gitlink",
            "evidence_kind": "declared_submodule_and_tree_gitlink" if sha else "declared_submodule_only",
        })
    for path, sha in sorted(links.items()):
        if path not in declared_paths:
            records.append({
                "name": None, "path": path, "url": None,
                "repository_revision": revision, "gitlink_commit": sha,
                "status": "undeclared_gitlink",
                "evidence_kind": "tree_gitlink_without_declaration",
            })
    return {"format": FORMAT, "repository_revision": revision,
            "read_only": True, "submodules": records}

def inspect_repository(root):
    root = Path(root).resolve()
    modules = (root / ".gitmodules").read_text(encoding="utf-8")
    revision = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    tree = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-r", "--full-tree", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout
    return build_evidence(modules, tree, revision)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=".", help="existing BDFS checkout (default: current directory)")
    args = ap.parse_args()
    try:
        evidence = inspect_repository(args.repo)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    json.dump(evidence, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
