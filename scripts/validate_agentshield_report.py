#!/usr/bin/env python3
"""Validate AgentShield findings, allowing only verified npm SRI false positives."""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import re
import sys
from pathlib import Path
from typing import Any

_INTEGRITY_RE = re.compile(
    r'^\s*"integrity"\s*:\s*"sha512-([A-Za-z0-9+/]+={0,2})",?\s*$'
)
_FALSE_POSITIVE_TITLE = "Hardcoded Azure storage account key"


def _integrity_digest_at_line(lines: list[str], line_number: int) -> str | None:
    if line_number < 1 or line_number > len(lines):
        return None
    match = _INTEGRITY_RE.match(lines[line_number - 1])
    if not match:
        return None
    encoded = match.group(1)
    try:
        decoded = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        return None
    return encoded if len(decoded) == 64 else None


def is_verified_npm_integrity_false_positive(
    finding: dict[str, Any], lockfile_lines: list[str]
) -> bool:
    """Suppress only exact scanner hits on a valid SHA-512 SRI lockfile field."""
    if (
        finding.get("severity") != "critical"
        or finding.get("category") != "secrets"
        or finding.get("title") != _FALSE_POSITIVE_TITLE
        or finding.get("file") != "package-lock.json"
        or not isinstance(finding.get("line"), int)
    ):
        return False

    digest = _integrity_digest_at_line(lockfile_lines, finding["line"])
    before = finding.get("fix", {}).get("before")
    return digest is not None and isinstance(before, str) and before == digest


def classify_report(report: dict[str, Any], lockfile_text: str) -> dict[str, Any]:
    findings = report.get("findings")
    summary = report.get("summary")
    if not isinstance(findings, list):
        raise ValueError("AgentShield report must contain a findings array")
    if not isinstance(summary, dict):
        raise ValueError("AgentShield report must contain a summary object")
    if not isinstance(summary.get("filesScanned"), int) or summary["filesScanned"] < 1:
        raise ValueError("AgentShield report summary must confirm at least one scanned file")
    if summary.get("totalFindings") != len(findings):
        raise ValueError("AgentShield report summary totalFindings does not match findings array")

    lines = lockfile_text.splitlines()
    suppressed: list[dict[str, Any]] = []
    unresolved_critical: list[dict[str, Any]] = []
    other: list[dict[str, Any]] = []

    for finding in findings:
        if not isinstance(finding, dict):
            raise ValueError("AgentShield findings must be JSON objects")
        if is_verified_npm_integrity_false_positive(finding, lines):
            suppressed.append(finding)
        elif finding.get("severity") == "critical":
            unresolved_critical.append(finding)
        else:
            other.append(finding)

    return {
        "total": len(findings),
        "verified_npm_integrity_false_positives": suppressed,
        "unresolved_critical": unresolved_critical,
        "other_findings": other,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--lockfile", required=True, type=Path)
    args = parser.parse_args(argv)

    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        lockfile_text = args.lockfile.read_text(encoding="utf-8")
        if not isinstance(report, dict):
            raise ValueError("AgentShield report root must be a JSON object")
        result = classify_report(report, lockfile_text)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"::error::Could not validate AgentShield report: {exc}", file=sys.stderr)
        return 2

    suppressed = result["verified_npm_integrity_false_positives"]
    critical = result["unresolved_critical"]
    other = result["other_findings"]
    print(
        "AgentShield findings: "
        f"{result['total']} total; "
        f"{len(suppressed)} verified npm SHA-512 integrity false positives; "
        f"{len(critical)} unresolved critical; "
        f"{len(other)} non-critical."
    )
    if critical:
        for finding in critical[:20]:
            print(
                "::error::Unresolved critical finding: "
                f"{finding.get('title', 'unknown')} "
                f"({finding.get('file', 'unknown')}:{finding.get('line', '?')})"
            )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
