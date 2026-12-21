#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Convert saved GitHub/Gerrit metadata into fail-closed BDFS source records.

This tool performs no network requests and never downloads source or patchsets.
Its input must be saved provider metadata. License evidence and observation
time are mandatory caller-supplied metadata.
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


def load_provider_response(path: Path):
    """Load saved JSON, removing Gerrit's anti-XSSI prefix when present."""
    raw = path.read_text(encoding="utf-8")
    if raw.startswith(")]}'"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else ""
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid provider JSON response: {exc}") from exc


def select_change(payload, change_number: int | None):
    """Select exactly one Gerrit change from an object or query-result array."""
    changes = payload if isinstance(payload, list) else [payload]
    if change_number is not None:
        changes = [item for item in changes
                   if isinstance(item, dict) and item.get("_number") == change_number]
    if len(changes) != 1 or not isinstance(changes[0], dict):
        raise ValueError("input must identify exactly one Gerrit change")
    return changes[0]


def _validate_license_and_time(license_expression: str, license_evidence_url: str,
                               redistribution_review: str, observed_at: str) -> None:
    if not isinstance(license_expression, str) or not license_expression.strip():
        raise ValueError("license expression must be supplied explicitly")
    parsed_evidence = urlparse(license_evidence_url)
    if parsed_evidence.scheme != "https" or not parsed_evidence.netloc:
        raise ValueError("license evidence URL must use HTTPS")
    if redistribution_review not in {"not_reviewed", "allowed", "restricted", "unknown"}:
        raise ValueError("unsupported redistribution review state")
    if not isinstance(observed_at, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})",
        observed_at,
    ):
        raise ValueError("observed_at must be an RFC 3339 date-time with timezone")


def build_source_record(change: dict, *, base_url: str, license_expression: str,
                        license_evidence_url: str, redistribution_review: str,
                        observed_at: str) -> dict:
    """Build a Gerrit record; never infer licensing or approval."""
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
    if parsed_base.scheme != "https" or not parsed_base.netloc or parsed_base.query or parsed_base.fragment:
        raise ValueError("Gerrit base URL must be HTTPS and cannot contain query or fragment")
    _validate_license_and_time(
        license_expression, license_evidence_url, redistribution_review, observed_at
    )

    review_state = REVIEW_STATES.get(str(change["status"]).upper(), "unknown")
    if change.get("work_in_progress") is True:
        review_state = "work_in_progress"

    project_path = quote(change["project"], safe="/")
    context_path = parsed_base.path.rstrip("/")
    canonical_url = f"{parsed_base.scheme}://{parsed_base.netloc}{context_path}/c/{project_path}/+/{number}"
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


def build_github_source_record(repository: dict, *, revision: str,
                               license_expression: str, license_evidence_url: str,
                               redistribution_review: str, observed_at: str) -> dict:
    """Build a GitHub repository record pinned to a caller-supplied full commit ID."""
    required = ("full_name", "html_url", "default_branch")
    missing = [key for key in required if not repository.get(key)]
    if missing:
        raise ValueError("GitHub repository metadata is missing required fields: " + ", ".join(missing))
    if not isinstance(revision, str) or not REVISION_RE.fullmatch(revision):
        raise ValueError("revision must be a full 40- to 64-character hex commit ID")
    full_name = repository["full_name"]
    if not isinstance(full_name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", full_name):
        raise ValueError("GitHub full_name must be owner/repository")
    parsed_url = urlparse(repository["html_url"])
    if (parsed_url.scheme != "https" or parsed_url.netloc.lower() != "github.com"
            or parsed_url.path.rstrip("/") != "/" + full_name
            or parsed_url.query or parsed_url.fragment):
        raise ValueError("GitHub canonical URL must match https://github.com/{full_name}")
    if not isinstance(repository["default_branch"], str) or not repository["default_branch"].strip():
        raise ValueError("GitHub default_branch must be a non-empty string")
    _validate_license_and_time(
        license_expression, license_evidence_url, redistribution_review, observed_at
    )
    return {
        "schema_version": "1.0",
        "provider": "github",
        "canonical_url": repository["html_url"],
        "project": full_name,
        "branch": repository["default_branch"],
        "revision": revision.lower(),
        "revision_kind": "git_commit",
        "review_state": "not_applicable",
        "license": {
            "expression": license_expression,
            "evidence_url": license_evidence_url,
            "redistribution_review": redistribution_review,
        },
        "observed_at": observed_at,
        "trust": {"classification": "untrusted", "execution_allowed": False},
        "source_notes": "Generated from saved GitHub repository metadata and an explicit commit pin; no source was fetched or executed.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("gerrit", "github"), default="gerrit")
    parser.add_argument("--input", required=True, type=Path, help="saved provider JSON response")
    parser.add_argument("--change", type=int, help="select a Gerrit change number from a query result")
    parser.add_argument("--revision", help="full commit ID required for GitHub repository metadata")
    parser.add_argument("--gerrit-base-url", default="https://gerrit.automotivelinux.org/gerrit")
    parser.add_argument("--license-expression", required=True)
    parser.add_argument("--license-evidence-url", required=True)
    parser.add_argument("--redistribution-review", default="not_reviewed",
                        choices=("not_reviewed", "allowed", "restricted", "unknown"))
    parser.add_argument("--observed-at", required=True, help="RFC 3339 observation timestamp with timezone")
    args = parser.parse_args()

    try:
        payload = load_provider_response(args.input)
        if args.provider == "gerrit":
            change = select_change(payload, args.change)
            record = build_source_record(
                change, base_url=args.gerrit_base_url,
                license_expression=args.license_expression,
                license_evidence_url=args.license_evidence_url,
                redistribution_review=args.redistribution_review,
                observed_at=args.observed_at,
            )
        else:
            if args.change is not None:
                raise ValueError("--change is only valid with --provider gerrit")
            if args.revision is None:
                raise ValueError("--revision is required with --provider github")
            if not isinstance(payload, dict):
                raise ValueError("GitHub input must be one repository metadata object")
            record = build_github_source_record(
                payload, revision=args.revision,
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
