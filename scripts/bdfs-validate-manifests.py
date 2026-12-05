#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate BDFS FHE/DTE and xnulinux platform capability profiles."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator, FormatChecker
    from referencing import Registry, Resource
except ImportError as exc:
    raise SystemExit("jsonschema is required: python3 -m pip install jsonschema") from exc

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = {
    "filesystem": ROOT / "schemas/bdfs/filesystem-hierarchy-profile.schema.json",
    "distribution": ROOT / "schemas/bdfs/linux-distribution-profile.schema.json",
    "kernel": ROOT / "schemas/bdfs/linux-kernel-profile.schema.json",
    "tree": ROOT / "schemas/bdfs/directory-tree-manifest.schema.json",
    "xnulinux": ROOT / "schemas/xnulinux-platform-capability.schema.json",
}


def validate_document(document_path: Path, kind: str) -> list[str]:
    schema_path = SCHEMAS[kind]
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        document = json.loads(document_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{document_path}: cannot read JSON: {exc}"]
    registry = Registry()
    if kind == "tree":
        digest_schema_path = ROOT / "schemas/uaapi/content-digest.schema.json"
        try:
            digest_schema = json.loads(digest_schema_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return [f"{digest_schema_path}: cannot read shared digest schema: {exc}"]
        digest_schema_uri = "https://bdfs.dev/schemas/uaapi/content-digest.schema.json"
        registry = Registry().with_resource(
            digest_schema_uri, Resource.from_contents(digest_schema)
        )
    validator = Draft202012Validator(
        schema, registry=registry, format_checker=FormatChecker()
    )
    failures = [
        f"{document_path}:{'/'.join(str(part) for part in error.absolute_path) or '<root>'}: {error.message}"
        for error in sorted(validator.iter_errors(document), key=lambda item: list(map(str, item.absolute_path)))
    ]
    if kind == "xnulinux" and not failures:
        observed_at = document.get("qualification", {}).get("observed_at", "")
        try:
            parsed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError("timezone offset is required")
        except (AttributeError, TypeError, ValueError) as exc:
            failures.append(f"{document_path}:qualification/observed_at: invalid RFC 3339 date-time: {exc}")
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles-root", type=Path, help="validate JSON profiles under filesystem/, distribution/, kernel/ and xnulinux/")
    parser.add_argument("--schema-kind", choices=sorted(SCHEMAS), help="schema kind for one manifest/document")
    parser.add_argument("--document", type=Path, help="one JSON document to validate")
    args = parser.parse_args(argv)
    if args.document and not args.schema_kind:
        parser.error("--document requires --schema-kind")
    if not args.document and not args.profiles_root:
        parser.error("provide --profiles-root or --document")

    failures: list[str] = []
    checked = 0
    if args.profiles_root:
        for folder, kind in (
            ("filesystem", "filesystem"),
            ("distribution", "distribution"),
            ("kernel", "kernel"),
            ("xnulinux", "xnulinux"),
        ):
            directory = args.profiles_root / folder
            if not directory.exists():
                continue
            for document in sorted(directory.glob("*.json")):
                checked += 1
                failures.extend(validate_document(document, kind))
    if args.document:
        checked += 1
        failures.extend(validate_document(args.document, args.schema_kind))

    if failures:
        for failure in failures:
            print(f"[bdfs-manifest][error] {failure}", file=sys.stderr)
        return 1
    print(f"BDFS manifest validation passed ({checked} document(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
