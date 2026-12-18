# SPDX-License-Identifier: GPL-2.0-or-later
"""Deterministic, side-effect-free planner for BDFS home/storage scrubbing.

This module consumes caller-supplied inventory and adapter evidence only. It
never walks the host filesystem, invokes commands, opens devices, or mutates.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

SCHEMA_VERSION = "1.0.0"
MAX_SCOPE_ITEMS = 100_000
MAX_PATH_LENGTH = 4096
_ALLOWED_DOMAINS = {
    "filesystem_integrity",
    "filesystem_metadata",
    "file_content_metadata",
    "storage_device_metadata",
}
_RESULT_STATES = {"passed", "failed", "unsupported", "unknown", "skipped"}


class PlanError(ValueError):
    """Raised when inventory, plan, or evidence violates the offline contract."""


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _normalized_absolute_path(path: Any) -> str:
    if not isinstance(path, str) or not path or len(path) > MAX_PATH_LENGTH:
        raise PlanError("path must be a non-empty bounded string")
    if "\x00" in path or not path.startswith("/"):
        raise PlanError("path must be an absolute POSIX path without NUL")
    if path != "/" and (path.endswith("/") or "//" in path):
        raise PlanError("path must be normalized")
    parts = path.split("/")
    if any(part in (".", "..") for part in parts):
        raise PlanError("path traversal or dot components are forbidden")
    return path


def validate_inventory(inventory: dict[str, Any]) -> None:
    if not isinstance(inventory, dict) or inventory.get("schema_version") != SCHEMA_VERSION:
        raise PlanError("unsupported inventory schema_version")
    scope = inventory.get("scope")
    entries = inventory.get("entries")
    if not isinstance(scope, dict) or not isinstance(entries, list):
        raise PlanError("inventory requires scope object and entries array")
    root = _normalized_absolute_path(scope.get("root"))
    if len(entries) > MAX_SCOPE_ITEMS:
        raise PlanError("entries exceeds bounded inventory limit")
    seen_ids: set[str] = set()
    seen_paths: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise PlanError("each entry must be an object")
        identity = entry.get("id")
        if not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", identity):
            raise PlanError("entry id is invalid")
        if identity in seen_ids:
            raise PlanError("duplicate entry id")
        seen_ids.add(identity)
        path = _normalized_absolute_path(entry.get("path"))
        if path != root and not path.startswith(root.rstrip("/") + "/"):
            raise PlanError("entry escapes declared scope root")
        if path in seen_paths:
            raise PlanError("duplicate entry path")
        seen_paths.add(path)
        if entry.get("kind") not in {"home", "subvolume", "mount", "partition", "device", "file"}:
            raise PlanError("unsupported entry kind")
        if entry.get("is_symlink") is True and entry.get("resolved_path") is not None:
            raise PlanError("symlink resolution is forbidden in the baseline contract")
        if entry.get("mount_boundary") is True and entry.get("included_mount") is not True:
            raise PlanError("entry crosses an undeclared mount boundary")
        digest = entry.get("content_sha256")
        if digest is not None and (not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)):
            raise PlanError("content_sha256 must be lowercase SHA-256")
    if inventory.get("domain") not in _ALLOWED_DOMAINS:
        raise PlanError("unknown scrub domain")


def build_plan(inventory: dict[str, Any], policy: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a stable plan. Requested mutations are represented as blocked."""
    validate_inventory(inventory)
    policy = policy or {}
    if not isinstance(policy, dict):
        raise PlanError("policy must be an object")
    requested = policy.get("requested_operations", ["inspect"])
    if not isinstance(requested, list) or not requested or any(not isinstance(x, str) or not x for x in requested):
        raise PlanError("requested_operations must be a non-empty string array")

    entries = sorted(inventory["entries"], key=lambda item: (item["path"], item["id"]))
    actions = []
    for operation in sorted(set(requested)):
        if operation in {"inspect", "inventory", "analyze", "verify", "report"}:
            status, authorization = "planned_read_only", False
        elif operation in {
            "btrfs_scrub_repair", "snapshot_create", "snapshot_delete",
            "home_convert", "file_replace", "metadata_normalize",
            "device_write", "format", "wipe", "secure_erase",
        }:
            status, authorization = "blocked_separate_authorization", True
        else:
            status, authorization = "unsupported_operation", True
        actions.append({
            "operation": operation,
            "status": status,
            "authorization_required": authorization,
            "entry_ids": [entry["id"] for entry in entries],
        })

    body = {
        "schema_version": SCHEMA_VERSION,
        "engine": "bdfs-home-storage-metadata-scrubber",
        "domain": inventory["domain"],
        "scope": inventory["scope"],
        "source_inventory_sha256": _sha256(inventory),
        "actions": actions,
        "entries": [{"id": e["id"], "path": e["path"], "kind": e["kind"]} for e in entries],
        "side_effects": False,
        "live_execution": False,
    }
    body["plan_sha256"] = _sha256(body)
    return body


def verify_plan(plan: dict[str, Any], current_inventory: dict[str, Any]) -> dict[str, Any]:
    """Compare a plan's source digest to current supplied inventory; no I/O."""
    validate_inventory(current_inventory)
    current = _sha256(current_inventory)
    expected = plan.get("source_inventory_sha256") if isinstance(plan, dict) else None
    return {
        "status": "current" if expected == current else "stale",
        "expected_inventory_sha256": expected,
        "current_inventory_sha256": current,
        "replan_required": expected != current,
    }


def build_result(plan: dict[str, Any], adapter_evidence: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Normalize supplied adapter observations; never executes an adapter."""
    if not isinstance(plan, dict):
        raise PlanError("plan must be an object")
    claimed_hash = plan.get("plan_sha256")
    unsigned = {key: value for key, value in plan.items() if key != "plan_sha256"}
    if not isinstance(claimed_hash, str) or claimed_hash != _sha256(unsigned):
        raise PlanError("plan digest is missing or invalid")
    evidence = adapter_evidence or []
    if not isinstance(evidence, list) or len(evidence) > MAX_SCOPE_ITEMS:
        raise PlanError("adapter_evidence must be a bounded array")
    normalized = []
    seen = set()
    for item in evidence:
        if not isinstance(item, dict):
            raise PlanError("adapter evidence entries must be objects")
        adapter_id = item.get("adapter_id")
        status = item.get("status")
        if not isinstance(adapter_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", adapter_id):
            raise PlanError("adapter_id is invalid")
        if adapter_id in seen:
            raise PlanError("duplicate adapter_id")
        seen.add(adapter_id)
        if status not in _RESULT_STATES:
            raise PlanError("unsupported adapter evidence status")
        digest = item.get("evidence_sha256")
        if digest is not None and (not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)):
            raise PlanError("evidence_sha256 must be lowercase SHA-256")
        coverage = item.get("coverage", [])
        warnings = item.get("warnings", [])
        if (not isinstance(coverage, list) or not all(isinstance(x, str) for x in coverage)
                or not isinstance(warnings, list) or not all(isinstance(x, str) for x in warnings)):
            raise PlanError("coverage and warnings must be string arrays")
        normalized.append({
            "adapter_id": adapter_id,
            "status": status,
            "evidence_sha256": digest,
            "coverage": sorted(set(coverage)),
            "warnings": sorted(set(warnings)),
        })
    normalized.sort(key=lambda item: item["adapter_id"])
    if any(item["status"] == "failed" for item in normalized):
        overall = "failed"
    elif any(item["status"] in {"unsupported", "unknown"} for item in normalized):
        overall = "partial"
    elif any(item["status"] == "passed" for item in normalized):
        overall = "passed"
    else:
        overall = "not_assessed"
    result = {
        "schema_version": SCHEMA_VERSION,
        "engine": plan["engine"],
        "plan_sha256": claimed_hash,
        "source_inventory_sha256": plan["source_inventory_sha256"],
        "overall_status": overall,
        "adapter_evidence": normalized,
        "execution_performed": False,
        "side_effects": False,
        "live_execution": False,
    }
    result["result_sha256"] = _sha256(result)
    return result
