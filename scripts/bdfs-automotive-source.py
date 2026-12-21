#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Convert saved, read-only Gerrit query metadata into a BDFS source record.

This tool performs no network requests and never downloads patchsets. Its input
must be a saved Gerrit REST query response (optionally with Gerrit's XSSI prefix).
License evidence and observation time are mandatory caller-supplied metadata.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote, urlparse


REVISION_RE = re.compile(r"^[0-9a-fA-F]{40,64}$")
REVIEW_STATES = {"NEW": "open", "DRAFT": "work_in_progress",
                 "MERGED": "merged", "ABANDONED": "abandoned"}


def load_gerrit_response(path: Path):
    """Load Gerrit's JSON response, removing its anti-XSSI prefix if present."""
    raw = path.read_text(encoding="utf-8")
    if raw.startswith(")]}'"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else ""
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid Gerrit JSON response: {exc}") from exc


def select_change(payload, change_number: int | None):
    """Select exactly one change from an object or query-result array."""
    changes = payload if isinstance(payload, list) else [payload]
    if change_number is not None:
        changes = [item for item in changes
                   if isinstance(item, dict) and item.get("_number") == change_number]
    if len(changes) != 1 or not isinstance(changes[0], dict):
        raise ValueError("input must identify exactly one Gerrit change")
    return changes[0]


def build_source_record(change: dict, *, base_url: str, license_expression: str,
                        license_evidence_url: str, redistribution_review: str,
                        observed_at: str) -> dict:
    """Build a fail-closed metadata record; never infer licensing or approval."""
    required = ("_number", "project", "branch", "current_revision", "status")
    missing = [key for key in required if not change.get(key)]
    if missing:
        raise ValueError("Gerrit change is missing required fields: " + ", ".join(missing))

    number = change["_number"]
    revision = change["current_revision"]
    if not isinstance(number, int) or number < 1:
        raise ValueError("Gerrit _number must be a positive integer")
    if not isinstance(revision, str) or not REVISION_RE.fullmatch(revision):
        raise ValueError("current_revision must be a full 40- to 64-character hex object ID")
    if not isinstance(change["project"], str) or not change["project"].strip():
        raise ValueError("Gerrit project must be a non-empty string")
    if not isinstance(change["branch"], str) or not change["branch"].strip():
        raise ValueError("Gerrit branch must be a non-empty string")

    parsed_base = urlparse(base_url)
    if parsed_base.scheme != "https" or not parsed_base.netloc or parsed_base.path not in ("", "/"):
        raise ValueError("Gerrit base URL must be an HTTPS origin without a path")
    if not license_expression.strip():
        raise ValueError("license expression must be supplied explicitly")
    parsed_evidence = urlparse(license_evidence_url)
    if parsed_evidence.scheme != "https" or not parsed_evidence.netloc:
        raise ValueError("license evidence URL must use HTTPS")
    if redistribution_review not in {"not_reviewed", "allowed", "restricted", "unknown"}:
        raise ValueError("unsupported redistribution review state")

    status = str(change["status"]).upper()
    review_state = REVIEW_STATES.get(status, "unknown")
    if change.get("work_in_progress") is True:
        review_state = "work_in_progress"

    project_path = quote(change["project"], safe="/")
    canonical_url = f"{parsed_base.scheme}://{parsed_base.netloc}/c/{project_path}/+/{number}"
    return {
        "schema_version": "1.0",
        "provider": "gerrit",
        "canonical_url": canonical_url,
        "project": change["project"],
        "branch": change["branch"],
        "revision": revision.lower(),
        "revision_kind": "gerrit_patchset",
        "change_number": number,
        "review_state": review_state,
        "license": {
            "expression": license_expression,
            "evidence_url": license_evidence_url,
            "redistribution_review": redistribution_review,
        },
        "observed_at": observed_at,
        "trust": {"classification": "untrusted", "execution_allowed": False},
        "source_notes": "Generated from saved Gerrit metadata only; no patchset was fetched or executed.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="saved Gerrit REST JSON response")
    parser.add_argument("--change", type=int, help="select a change number from a query result")
    parser.add_argument("--gerrit-base-url", default="https://gerrit.automotivelinux.org")
    parser.add_argument("--license-expression", required=True)
    parser.add_argument("--license-evidence-url", required=True)
    parser.add_argument("--redistribution-review", default="not_reviewed",
                        choices=("not_reviewed", "allowed", "restricted", "unknown"))
    parser.add_argument("--observed-at", required=True, help="RFC 3339 UTC observation timestamp")
    args = parser.parse_args()

    try:
        payload = load_gerrit_response(args.input)
        change = select_change(payload, args.change)
        record = build_source_record(
            change,
            base_url=args.gerrit_base_url,
            license_expression=args.license_expression,
            license_evidence_url=args.license_evidence_url,
            redistribution_review=args.redistribution_review,
            observed_at=args.observed_at,
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    json.dump(record, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
