#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate a BDFS imaging request against a supplied Suite metadata snapshot.

This bridge is deliberately metadata-only: it never imports or executes a backend,
inspects the host, resolves a remote repository, or performs filesystem operations
other than reading the caller-supplied JSON documents.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


class PlanError(ValueError):
    """Raised when request and Suite metadata cannot be safely reconciled."""


_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$", re.IGNORECASE)
_CAPABILITY_ID = re.compile(r"^[a-z][a-z0-9_.-]{0,95}$")
_CAPABILITY_STATUSES = {"supported", "partial", "unsupported", "unverified"}


def _read_json(path: str | Path) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PlanError(f"cannot read JSON input {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise PlanError(f"JSON input {path} must contain an object")
    return value


def _validate_capability_snapshot(
    capabilities: dict[str, Any], *, backend_id: str, revision: str,
    source_repository: str,
) -> tuple[set[str], set[str], str]:
    """Validate Suite's real v1 capability() shape and return qualified IDs."""
    if capabilities.get("backend_id") != backend_id:
        raise PlanError("Suite capability snapshot backend_id does not match the request")
    if capabilities.get("source_revision") != revision:
        raise PlanError("Suite capability snapshot source_revision does not match the request")
    if capabilities.get("source_repository") != source_repository:
        raise PlanError("Suite capability snapshot source_repository does not match its description")
    if capabilities.get("adapter_mode") != "metadata-only":
        raise PlanError("Suite capability snapshot is not metadata-only")
    if capabilities.get("execution_available") is not False:
        raise PlanError("Suite capability snapshot must explicitly disable execution")

    inventory_status = capabilities.get("inventory_status")
    if inventory_status not in {"unverified", "reviewed"}:
        raise PlanError("Suite inventory_status must be 'unverified' or 'reviewed'")
    advertised = capabilities.get("capabilities")
    if not isinstance(advertised, list):
        raise PlanError("Suite capability snapshot must contain a capabilities array")

    seen: set[str] = set()
    supported: set[str] = set()
    unqualified: set[str] = set()
    for item in advertised:
        if not isinstance(item, dict):
            raise PlanError("each Suite capability entry must be an object")
        capability_id = item.get("id")
        if not isinstance(capability_id, str) or not _CAPABILITY_ID.fullmatch(capability_id):
            raise PlanError("Suite capability entry has an invalid id")
        if capability_id in seen:
            raise PlanError(f"Suite capability snapshot contains duplicate id {capability_id!r}")
        seen.add(capability_id)
        status = item.get("status")
        if status not in _CAPABILITY_STATUSES:
            raise PlanError(f"Suite capability {capability_id!r} has an invalid status")
        evidence = item.get("evidence", [])
        if not isinstance(evidence, list):
            raise PlanError(f"Suite capability {capability_id!r} evidence must be an array")
        if status != "unverified":
            if not evidence:
                raise PlanError(f"Suite capability {capability_id!r} requires evidence")
            for record in evidence:
                if not isinstance(record, dict):
                    raise PlanError(f"Suite capability {capability_id!r} evidence item must be an object")
                if record.get("source_revision") != revision:
                    raise PlanError(f"Suite capability {capability_id!r} evidence revision does not match the pin")
                if not isinstance(record.get("evidence_ref"), str) or not record["evidence_ref"].strip():
                    raise PlanError(f"Suite capability {capability_id!r} evidence_ref is required")
                if not isinstance(record.get("kind"), str) or not record["kind"].strip():
                    raise PlanError(f"Suite capability {capability_id!r} evidence kind is required")
        elif evidence:
            raise PlanError(f"unverified Suite capability {capability_id!r} must not carry reviewed evidence")
        if status == "supported" and inventory_status == "reviewed":
            supported.add(capability_id)
        else:
            unqualified.add(capability_id)

    return supported, unqualified, inventory_status


def build_plan(
    job: dict[str, Any],
    description: dict[str, Any],
    capabilities: dict[str, Any],
    schema: dict[str, Any],
) -> dict[str, Any]:
    """Return a deterministic, non-executable reconciliation result."""
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(job), key=lambda error: list(error.absolute_path))
    if errors:
        details = "; ".join(
            f"{'/'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
            for error in errors
        )
        raise PlanError(f"invalid BDFS imaging job: {details}")

    backend = job["backend"]
    if backend["selection"] != "pinned":
        raise PlanError("Suite reconciliation requires an explicitly pinned backend")
    backend_id = backend["backend_id"]
    revision = backend["revision"]
    if not _REVISION.fullmatch(revision):
        raise PlanError("BDFS backend revision must be an immutable Git SHA")

    required_description = {
        "contract_version": "v1",
        "backend_id": backend_id,
        "source_revision": revision,
        "adapter_mode": "metadata-only",
        "execution_available": False,
    }
    for field, expected in required_description.items():
        if description.get(field) != expected:
            raise PlanError(f"Suite description {field!r} does not match the pinned request")
    if description.get("generation") != job["source"]["generation"]:
        raise PlanError("Suite generation does not match the job source generation")
    source_repository = description.get("source_repository")
    if not isinstance(source_repository, str) or not source_repository.strip():
        raise PlanError("Suite description must identify its source repository")

    supported, unqualified, inventory_status = _validate_capability_snapshot(
        capabilities,
        backend_id=backend_id,
        revision=revision,
        source_repository=source_repository,
    )
    requested = backend.get("requested_capabilities", [])
    blocked = sorted(set(requested) - supported)
    return {
        "schema_version": "1.0.0",
        "job_id": job["job_id"],
        "backend": {
            "backend_id": backend_id,
            "revision": revision,
            "generation": job["source"]["generation"],
        },
        "result": "blocked" if inventory_status != "reviewed" or blocked else "plan-only",
        "inventory_status": inventory_status,
        "requested_capabilities": requested,
        "unsupported_or_unverified_capabilities": sorted(set(blocked) | (set(requested) & unqualified)),
        "execution_mode": "plan-only",
        "execution_allowed": False,
        "mutations_authorized": False,
        "writes_performed": False,
        "reason": (
            "one or more requested capabilities lack reviewed supported evidence; no operation may execute"
            if inventory_status != "reviewed" or blocked
            else "all requested capabilities have reviewed evidence; metadata reconciliation only and runtime execution remains disabled"
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", required=True, help="BDFS job JSON file")
    parser.add_argument("--suite-description", required=True, help="Suite describe() JSON snapshot")
    parser.add_argument("--suite-capabilities", required=True, help="Suite capabilities() JSON snapshot")
    parser.add_argument(
        "--schema",
        default=str(Path(__file__).resolve().parents[1] / "schemas/bdfs/linux-imaging-job.schema.json"),
        help="BDFS job schema path",
    )
    args = parser.parse_args(argv)
    try:
        plan = build_plan(
            _read_json(args.job),
            _read_json(args.suite_description),
            _read_json(args.suite_capabilities),
            _read_json(args.schema),
        )
    except PlanError as exc:
        print(json.dumps({"result": "rejected", "reason": str(exc)}, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(plan, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
