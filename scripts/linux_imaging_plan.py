#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate a BDFS imaging request against a supplied Suite metadata snapshot.

This bridge is deliberately metadata-only: it never imports or executes a backend,
inspects the host, resolves a remote repository, or performs filesystem operations
other than reading the three caller-supplied JSON documents.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


class PlanError(ValueError):
    """Raised when request and Suite metadata cannot be safely reconciled."""


def _read_json(path: str | Path) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PlanError(f"cannot read JSON input {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise PlanError(f"JSON input {path} must contain an object")
    return value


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

    required_description = {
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

    if capabilities.get("backend_id") != backend_id:
        raise PlanError("Suite capability snapshot backend_id does not match the request")
    if capabilities.get("source_revision") != revision:
        raise PlanError("Suite capability snapshot source_revision does not match the request")
    if capabilities.get("source_repository") != description.get("source_repository"):
        raise PlanError("Suite capability snapshot source_repository does not match its description")
    if capabilities.get("adapter_mode") != "metadata-only":
        raise PlanError("Suite capability snapshot is not metadata-only")
    if capabilities.get("execution_available") is not False:
        raise PlanError("Suite capability snapshot must explicitly disable execution")

    advertised = capabilities.get("capabilities")
    if not isinstance(advertised, list):
        raise PlanError("Suite capability snapshot must contain a capabilities array")

    requested = backend.get("requested_capabilities", [])
    advertised_ids = {
        item.get("id") for item in advertised if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    unsupported = sorted(set(requested) - advertised_ids)
    inventory_status = capabilities.get("inventory_status", "unknown")

    return {
        "schema_version": "1.0.0",
        "job_id": job["job_id"],
        "backend": {
            "backend_id": backend_id,
            "revision": revision,
            "generation": job["source"]["generation"],
        },
        "result": "blocked" if inventory_status != "qualified" or unsupported else "plan-only",
        "inventory_status": inventory_status,
        "requested_capabilities": requested,
        "unsupported_or_unverified_capabilities": unsupported,
        "execution_mode": "plan-only",
        "execution_allowed": False,
        "mutations_authorized": False,
        "writes_performed": False,
        "reason": (
            "backend capability evidence is not qualified; no operation may execute"
            if inventory_status != "qualified" or unsupported
            else "metadata reconciliation only; runtime execution remains disabled"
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
