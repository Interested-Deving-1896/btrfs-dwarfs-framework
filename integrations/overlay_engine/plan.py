#!/usr/bin/env python3
"""Plan safe upstream-submodule to BDFS-overlay synchronization.

This first version is deliberately offline and plan-only. It never fetches,
copies, deletes, stages, commits, or pushes repository content.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any

SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class RegistryError(ValueError):
    """Raised when the integration registry is ambiguous or unsafe."""


def _repo_path(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise RegistryError(f"{field} must be a non-empty repository path")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "." in path.parts:
        raise RegistryError(f"{field} must be a normalized relative path: {value!r}")
    if not value.startswith("integrations/"):
        raise RegistryError(f"{field} must remain under integrations/: {value!r}")
    return value.rstrip("/")


def load_registry(path: str | Path) -> dict[str, Any]:
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RegistryError(f"cannot read registry: {exc}") from exc
    return load_registry_from_document(document)


def load_registry_from_document(document: Any) -> dict[str, Any]:
    if not isinstance(document, dict) or document.get("schema_version") != "1.0":
        raise RegistryError("registry schema_version must be '1.0'")
    integrations = document.get("integrations")
    if not isinstance(integrations, list) or not integrations:
        raise RegistryError("registry integrations must be a non-empty array")

    names: set[str] = set()
    upstream_paths: set[str] = set()
    overlay_paths: set[str] = set()
    for item in integrations:
        if not isinstance(item, dict):
            raise RegistryError("each integration entry must be an object")
        name = item.get("name")
        if not isinstance(name, str) or not name or name in names:
            raise RegistryError(f"missing or duplicate integration name: {name!r}")
        names.add(name)
        upstream = _repo_path(item.get("upstream_path"), "upstream_path")
        overlay = _repo_path(item.get("overlay_path"), "overlay_path")
        if upstream == overlay:
            raise RegistryError(f"{name}: upstream and overlay paths must differ")
        if upstream in upstream_paths or overlay in overlay_paths:
            raise RegistryError(f"{name}: duplicate upstream or overlay path")
        if upstream in overlay_paths or overlay in upstream_paths:
            raise RegistryError(f"{name}: a path is reused across upstream and overlay roles")
        upstream_paths.add(upstream)
        overlay_paths.add(overlay)
        url = item.get("upstream_url")
        if not isinstance(url, str) or not url.startswith("https://"):
            raise RegistryError(f"{name}: upstream_url must use HTTPS")
        pin = item.get("pinned_commit")
        if not isinstance(pin, str) or not SHA_RE.fullmatch(pin):
            raise RegistryError(f"{name}: pinned_commit must be a full lowercase 40-character SHA")
        if item.get("sync_policy") != "copy-upstream-then-reconcile":
            raise RegistryError(f"{name}: unsupported sync_policy")
    return document


def build_plan(registry: dict[str, Any], target_commit: str | None = None) -> dict[str, Any]:
    if target_commit is not None and not SHA_RE.fullmatch(target_commit):
        raise RegistryError("target_commit must be a full lowercase 40-character SHA")
    operations = []
    for item in sorted(registry["integrations"], key=lambda entry: entry["name"]):
        operations.append({
            "integration": item["name"],
            "source_submodule": item["upstream_path"],
            "source_pinned_commit": item["pinned_commit"],
            "target_overlay": item["overlay_path"],
            "requested_target_commit": target_commit or item["pinned_commit"],
            "steps": [
                "materialize-the-exact-upstream-commit-in-an-isolated-staging-area",
                "compare-staged-content-with-the-existing-bdfs-overlay",
                "stop-and-report-any-conflicting-or-bdfs-owned-changes",
                "require-explicit-reconciliation-before-updating-the-overlay",
                "record-the-new-submodule-pin-and-overlay-provenance-together",
            ],
            "writes_performed": False,
        })
    return {
        "engine": "BDFS Integrations Overlay Engine",
        "plan_version": "1.0",
        "mode": "offline-plan-only",
        "operations": operations,
        "safety": {
            "automatic_overwrite": False,
            "automatic_deletion": False,
            "network_access": False,
            "repository_writes": False,
            "conflict_policy": "stop-and-require-human-reconciliation",
            "pin_policy": "full-immutable-commit-sha",
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default="integrations/overlay-registry.json")
    parser.add_argument("--target-commit", help="optional full commit SHA to plan for every registered integration")
    parser.add_argument("--output", help="write plan JSON to this path (stdout by default)")
    args = parser.parse_args(argv)
    try:
        registry = load_registry(args.registry)
        plan = build_plan(registry, args.target_commit)
    except RegistryError as exc:
        print(f"integrations-overlay: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(plan, indent=2, sort_keys=True) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
