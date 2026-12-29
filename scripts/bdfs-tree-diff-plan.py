#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Build a deterministic, non-executable reconciliation plan from two BDFS tree manifests.

The expected manifest is the desired tree; the actual manifest is the observed
tree. This tool only reads JSON and writes a plan. It never changes a target.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import sys
from pathlib import Path
from typing import Any

ROOT_KINDS = {
    "repository-source", "kernel-source", "kernel-build", "distro-source",
    "package-staging", "target-rootfs", "btrfs-metadata",
}
SHA256 = re.compile(r"^[a-f0-9]{64}$")


def _validate_symlink_target(link_path: str, target: str) -> None:
    """Reject symlink targets that are absolute or lexically escape the manifest root."""
    if (not target or target.startswith("/") or "\\" in target or "\x00" in target
            or re.match(r"^[A-Za-z]:", target)):
        raise ValueError(f"unsafe symlink target {target!r} for {link_path!r}")
    parent = link_path.rpartition("/")[0] or "."
    resolved = posixpath.normpath(posixpath.join(parent, target))
    if resolved == ".." or resolved.startswith("../") or resolved.startswith("/"):
        raise ValueError(f"symlink target {target!r} escapes manifest root at {link_path!r}")


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: cannot read JSON: {exc}") from exc
    if not isinstance(document, dict):
        raise ValueError(f"{path}: manifest must be a JSON object")
    if document.get("schema_version") != "1.0":
        raise ValueError(f"{path}: unsupported schema_version")
    if document.get("root_kind") not in ROOT_KINDS:
        raise ValueError(f"{path}: invalid root_kind")
    manifest_id = document.get("manifest_id")
    if not isinstance(manifest_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,95}", manifest_id):
        raise ValueError(f"{path}: invalid manifest_id")
    entries = document.get("entries")
    if not isinstance(entries, list):
        raise ValueError(f"{path}: entries must be an array")
    indexed: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError(f"{path}: every entry must be an object")
        rel = entry.get("path")
        if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
            raise ValueError(f"{path}: invalid relative path {rel!r}")
        parts = rel.split("/")
        if any(part in ("", ".", "..") for part in parts):
            raise ValueError(f"{path}: unsafe relative path {rel!r}")
        if rel in indexed:
            raise ValueError(f"{path}: duplicate path {rel!r}")
        if entry.get("type") not in ("directory", "file", "symlink", "special"):
            raise ValueError(f"{path}: invalid entry type for {rel!r}")
        mode = entry.get("mode")
        if not isinstance(mode, str) or not re.fullmatch(r"[0-7]{3,4}", mode):
            raise ValueError(f"{path}: invalid mode for {rel!r}")
        if entry["type"] == "file":
            if not isinstance(entry.get("size"), int) or entry["size"] < 0:
                raise ValueError(f"{path}: invalid file size for {rel!r}")
            if not isinstance(entry.get("sha256"), str) or not SHA256.fullmatch(entry["sha256"]):
                raise ValueError(f"{path}: invalid SHA-256 for {rel!r}")
        if entry["type"] == "symlink":
            target = entry.get("symlink_target")
            if not isinstance(target, str):
                raise ValueError(f"{path}: missing symlink target for {rel!r}")
            _validate_symlink_target(rel, target)
        indexed[rel] = entry
    for rel, entry in indexed.items():
        parent = rel.rpartition("/")[0]
        if parent in indexed and indexed[parent].get("type") != "directory":
            raise ValueError(f"{path}: parent path {parent!r} is not a directory")
    return document | {"_entries_by_path": indexed}


def compare(expected: dict[str, Any], actual: dict[str, Any], plan_id: str | None = None) -> dict[str, Any]:
    if expected["root_kind"] != actual["root_kind"]:
        raise ValueError("expected and actual manifests must have the same root_kind")
    expected_profile = expected.get("profile_id")
    actual_profile = actual.get("profile_id")
    if expected_profile and actual_profile and expected_profile != actual_profile:
        raise ValueError("expected and actual manifests have different profile_id values")

    wanted = expected.get("_entries_by_path") or {
        entry["path"]: entry for entry in expected.get("entries", [])
    }
    observed = actual.get("_entries_by_path") or {
        entry["path"]: entry for entry in actual.get("entries", [])
    }
    # compare() is also a public in-memory API; validate here as well as during
    # file loading so callers cannot bypass symlink containment checks.
    for rel, entry in list(wanted.items()) + list(observed.items()):
        if entry.get("type") == "symlink":
            target = entry.get("symlink_target")
            if not isinstance(target, str):
                raise ValueError(f"missing symlink target for {rel!r}")
            _validate_symlink_target(rel, target)
    operations: list[dict[str, Any]] = []

    def add(action: str, path: str, *, before: Any = None, after: Any = None,
            destructive: bool = False, review_required: bool = False) -> None:
        item: dict[str, Any] = {
            "action": action,
            "path": path,
            "destructive": destructive,
            "review_required": review_required,
        }
        if before is not None:
            item["before"] = before
        if after is not None:
            item["after"] = after
        operations.append(item)

    for path in sorted(set(observed) - set(wanted), key=lambda value: (-value.count("/"), value)):
        entry = observed[path]
        add("remove_entry", path, before=entry, destructive=True,
            review_required=entry["type"] == "special")

    for path in sorted(set(wanted) - set(observed), key=lambda value: (value.count("/"), value)):
        entry = wanted[path]
        action = {
            "directory": "create_directory",
            "file": "create_file",
            "symlink": "create_symlink",
            "special": "manual_review_special_entry",
        }[entry["type"]]
        add(action, path, after=entry, review_required=entry["type"] == "special")

    for path in sorted(set(wanted) & set(observed)):
        new = wanted[path]
        old = observed[path]
        if new["type"] != old["type"]:
            add("replace_entry", path, before=old, after=new, destructive=True,
                review_required="special" in (new["type"], old["type"]))
            continue
        if new["type"] == "file" and (new["sha256"] != old["sha256"] or new["size"] != old["size"]):
            add("replace_file_content", path,
                before={"sha256": old["sha256"], "size": old["size"]},
                after={"sha256": new["sha256"], "size": new["size"]},
                destructive=True)
        elif new["type"] == "symlink" and new["symlink_target"] != old["symlink_target"]:
            add("replace_symlink_target", path,
                before={"symlink_target": old["symlink_target"]},
                after={"symlink_target": new["symlink_target"]},
                destructive=True)
        elif new["type"] == "special":
            stable_new = {key: value for key, value in new.items() if key != "device_id"}
            stable_old = {key: value for key, value in old.items() if key != "device_id"}
            if stable_new != stable_old:
                add("manual_review_special_entry", path, before=stable_old, after=stable_new,
                    review_required=True)
                continue
        if new["mode"] != old["mode"]:
            add("set_mode", path,
                before={"mode": old["mode"]}, after={"mode": new["mode"]},
                review_required=new["type"] == "special")

    # Operations are already grouped by action class; sort each group by path
    # to keep output deterministic without obscuring parent/child ordering.
    priority = {
        "remove_entry": 0,
        "create_directory": 1,
        "create_file": 2,
        "create_symlink": 3,
        "manual_review_special_entry": 4,
        "replace_entry": 5,
        "replace_file_content": 6,
        "replace_symlink_target": 7,
        "set_mode": 8,
    }
    operations.sort(key=lambda item: (priority[item["action"]],
                                      -item["path"].count("/") if item["action"] == "remove_entry" else item["path"].count("/") if item["action"] == "create_directory" else 0,
                                      item["path"], item["action"]))
    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "plan_id": plan_id or "bdfs-plan-" + hashlib.sha256(
            (json.dumps({key: value for key, value in expected.items() if key != "_entries_by_path"},
                        sort_keys=True, separators=(",", ":")) + "\0" +
             json.dumps({key: value for key, value in actual.items() if key != "_entries_by_path"},
                        sort_keys=True, separators=(",", ":"))).encode("utf-8")
        ).hexdigest()[:16],
        "root_kind": expected["root_kind"],
        "profile_id": expected_profile or actual_profile,
        "expected_manifest_id": expected["manifest_id"],
        "actual_manifest_id": actual["manifest_id"],
        "direction": "reconcile-actual-to-expected",
        "plan_only": True,
        "executable": False,
        "operation_count": len(operations),
        "operations": operations,
    }
    return {key: value for key, value in payload.items() if value is not None}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", required=True, type=Path, help="desired tree manifest")
    parser.add_argument("--actual", required=True, type=Path, help="observed tree manifest")
    parser.add_argument("--plan-id", help="optional stable plan identifier")
    parser.add_argument("--output", type=Path, help="write JSON here; stdout when omitted")
    args = parser.parse_args(argv)
    try:
        plan = compare(load_manifest(args.expected), load_manifest(args.actual), args.plan_id)
        payload = json.dumps(plan, indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(payload, encoding="utf-8")
        else:
            sys.stdout.write(payload)
    except (OSError, ValueError) as exc:
        print(f"bdfs-tree-diff-plan: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
