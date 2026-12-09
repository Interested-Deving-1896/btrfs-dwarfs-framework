#!/usr/bin/env python3
"""Validate a BDFS userspace target profile; validation does not imply support."""
import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", type=Path)
    parser.add_argument("--schema", type=Path, default=Path("schemas/userspace-target-profile-v1.schema.json"))
    args = parser.parse_args()
    try:
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
        profile = json.loads(args.profile.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(profile), key=lambda error: list(map(str, error.path)))
    if errors:
        for error in errors:
            path = "/".join(map(str, error.path)) or "$"
            print(f"{path}: {error.message}", file=sys.stderr)
        return 1
    print(f"valid profile: {profile['profile_id']} (support={profile['support']['state']}, evidence={profile['support']['evidence_level']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
