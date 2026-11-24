"""Tests for the read-only README fleet inventory."""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

MODULE_PATH = Path(__file__).parents[1] / "scripts" / "readme-fleet-inventory.py"
SPEC = importlib.util.spec_from_file_location("readme_fleet_inventory", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
build_inventory = MODULE.build_inventory
main = MODULE.main


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def make_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    git_init = subprocess.run(
        ["git", "init", str(root)], check=True, capture_output=True, text=True
    )
    del git_init
    git(root, "config", "user.email", "test@example.invalid")
    git(root, "config", "user.name", "Inventory Test")
    return root


def test_inventory_is_deterministic_and_tracks_nested_readmes(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "README.md").write_text("# root\n<!-- AI:start:ci -->\n", encoding="utf-8")
    nested = root / "docs" / "nested"
    nested.mkdir(parents=True)
    (nested / "README.md").write_text("# docs\n<!-- HUMAN:start -->\n", encoding="utf-8")
    (root / "notes.txt").write_text("not a readme", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-m", "fixture")

    inventory = build_inventory(root)
    assert inventory["schema_version"] == 1
    assert inventory["readme_count"] == 2
    assert [item["path"] for item in inventory["readmes"]] == [
        "docs/nested/README.md", "README.md"
    ]
    assert inventory["readmes"][0]["human_sections"] == 1
    assert inventory["readmes"][1]["ai_sections"] == 1
    assert build_inventory(root) == inventory


def test_untracked_and_symlink_readmes_are_not_followed(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    outside = tmp_path / "outside.md"
    outside.write_text("# outside", encoding="utf-8")
    (root / "README.md").write_text("# tracked", encoding="utf-8")
    nested = root / "linked"
    nested.mkdir()
    (nested / "README.md").symlink_to(outside)
    git(root, "add", "README.md", "linked/README.md")
    git(root, "commit", "-m", "fixture")
    (root / "untracked").mkdir()
    (root / "untracked" / "README.md").write_text("# untracked", encoding="utf-8")

    inventory = build_inventory(root)
    assert [item["path"] for item in inventory["readmes"]] == ["README.md"]


def test_cli_writes_valid_json_and_markdown(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    (root / "README.md").write_text("# example\n", encoding="utf-8")
    git(root, "add", "README.md")
    git(root, "commit", "-m", "fixture")
    json_path = tmp_path / "out" / "inventory.json"
    markdown_path = tmp_path / "out" / "inventory.md"

    assert main([
        "--root", str(root),
        "--output-json", str(json_path),
        "--output-markdown", str(markdown_path),
    ]) == 0
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["readme_count"] == 1
    assert "README fleet inventory" in markdown_path.read_text(encoding="utf-8")
