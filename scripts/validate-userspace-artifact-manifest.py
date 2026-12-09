#!/usr/bin/env python3
"""Validate a BDFS userspace artifact manifest; never fetches or executes artifacts."""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

DEFAULT_SCHEMA = Path("schemas/userspace-artifact-manifest-v1.schema.json")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    args = parser.parse_args()
    try:
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(manifest), key=lambda error: list(map(str, error.path)))
    if errors:
        for error in errors:
            path = "/".join(map(str, error.path)) or "$"
            print(f"{path}: {error.message}", file=sys.stderr)
        return 1
    if manifest["artifact_state"] == "available":
        parsed = urlsplit(manifest["artifact"]["uri"])
        if parsed.scheme not in {"https", "oci"} or (parsed.scheme == "https" and not parsed.netloc):
            print("artifact/uri: only HTTPS or OCI references are accepted", file=sys.stderr)
            return 1
        if manifest["profile"]["sha256"] == "0" * 64:
            print("profile/sha256: zero digest is not valid evidence", file=sys.stderr)
            return 1
    print(f"valid artifact manifest: {manifest['manifest_id']} (state={manifest['artifact_state']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
