#!/usr/bin/env python3
"""Validate BDFS package/environment schemas and synthetic contract fixtures."""

from __future__ import annotations

import json
import sys
from pathlib import Path, PurePosixPath

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"


def load_json(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def validate_schema(schema_path: Path, instance_path: Path) -> None:
    schema = load_json(schema_path)
    instance = load_json(instance_path)
    Draft202012Validator.check_schema(schema)
    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(instance),
        key=lambda error: list(map(str, error.absolute_path)),
    )
    if errors:
        details = "; ".join(
            f"{'/'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
            for error in errors
        )
        raise ValueError(f"{instance_path.relative_to(ROOT)}: {details}")


def validate_relative_paths(value, location: str = "$") -> None:
    """Reject absolute paths, traversal segments, and Windows-style separators."""
    if isinstance(value, dict):
        for key, child in value.items():
            child_location = f"{location}.{key}"
            if key in {"path"} and isinstance(child, str):
                path = PurePosixPath(child)
                if path.is_absolute() or ".." in path.parts or "\\" in child:
                    raise ValueError(f"{child_location}: unsafe relative path {child!r}")
            validate_relative_paths(child, child_location)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            validate_relative_paths(child, f"{location}[{index}]")


def expect_invalid(schema: dict, instance: dict, label: str) -> None:
    if Draft202012Validator(schema, format_checker=FormatChecker()).is_valid(instance):
        raise AssertionError(f"negative fixture unexpectedly passed: {label}")


def main() -> int:
    recipe_schema = load_json(CONTRACTS / "package-recipe.schema.json")
    manifest_schema = load_json(CONTRACTS / "package-manifest.schema.json")
    environment_schema = load_json(CONTRACTS / "environment-dependency.schema.json")

    fixtures = [
        (recipe_schema, CONTRACTS / "examples/hello-world.recipe.json"),
        (manifest_schema, CONTRACTS / "examples/hello-world.package-manifest.json"),
        (environment_schema, CONTRACTS / "examples/environment-dependencies.json"),
    ]
    for schema, fixture in fixtures:
        Draft202012Validator.check_schema(schema)
        instance = load_json(fixture)
        errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(instance))
        if errors:
            raise ValueError(f"{fixture.relative_to(ROOT)}: " + "; ".join(e.message for e in errors))
        validate_relative_paths(instance)

    recipe = load_json(CONTRACTS / "examples/hello-world.recipe.json")
    bad_commit = json.loads(json.dumps(recipe))
    bad_commit["source"]["commit"] = "main"
    expect_invalid(recipe_schema, bad_commit, "mutable source ref")

    bad_sandbox = json.loads(json.dumps(recipe))
    bad_sandbox["sandbox"]["read_only_source"] = False
    expect_invalid(recipe_schema, bad_sandbox, "writable source")

    bad_path = json.loads(json.dumps(recipe))
    bad_path["outputs"][0]["path"] = "../escape.deb"
    if not Draft202012Validator(recipe_schema, format_checker=FormatChecker()).is_valid(bad_path):
        pass
    try:
        validate_relative_paths(bad_path)
    except ValueError:
        pass
    else:
        raise AssertionError("path traversal fixture unexpectedly passed")

    manifest = load_json(CONTRACTS / "examples/hello-world.package-manifest.json")
    alpine_apk = json.loads(json.dumps(manifest))
    alpine_apk["package"]["ecosystem"] = "alpine"
    alpine_apk["artifacts"][0]["package_format"] = "alpine-apk"
    alpine_apk["artifacts"][0]["package_ecosystem"] = "alpine"
    if not Draft202012Validator(manifest_schema, format_checker=FormatChecker()).is_valid(alpine_apk):
        raise AssertionError("valid Alpine APK package manifest was rejected")

    android_apk = json.loads(json.dumps(manifest))
    android_apk["package"]["ecosystem"] = "android"
    android_apk["artifacts"][0]["package_format"] = "android-apk"
    android_apk["artifacts"][0]["package_ecosystem"] = "android"
    if not Draft202012Validator(manifest_schema, format_checker=FormatChecker()).is_valid(android_apk):
        raise AssertionError("valid Android APK package manifest was rejected")

    ambiguous_apk = json.loads(json.dumps(manifest))
    ambiguous_apk["artifacts"][0]["package_format"] = "apk"
    expect_invalid(manifest_schema, ambiguous_apk, "ambiguous generic APK format")

    package_ecosystem_mismatch = json.loads(json.dumps(alpine_apk))
    package_ecosystem_mismatch["package"]["ecosystem"] = "android"
    expect_invalid(manifest_schema, package_ecosystem_mismatch, "APK package-level ecosystem mismatch")

    missing_apk_ecosystem = json.loads(json.dumps(alpine_apk))
    del missing_apk_ecosystem["artifacts"][0]["package_ecosystem"]
    expect_invalid(manifest_schema, missing_apk_ecosystem, "APK without ecosystem discriminator")

    mismatched_apk_ecosystem = json.loads(json.dumps(alpine_apk))
    mismatched_apk_ecosystem["artifacts"][0]["package_ecosystem"] = "android"
    expect_invalid(manifest_schema, mismatched_apk_ecosystem, "Alpine APK with Android ecosystem")

    pwa_artifact = json.loads(json.dumps(manifest))
    pwa_artifact["artifacts"][0]["artifact_kind"] = "web-app"
    pwa_artifact["artifacts"][0]["format"] = "web-app"
    pwa_artifact["artifacts"][0]["media_type"] = "application/zip"
    if not Draft202012Validator(manifest_schema, format_checker=FormatChecker()).is_valid(pwa_artifact):
        raise AssertionError("valid PWA web-app artifact was rejected")

    pwa_as_package = json.loads(json.dumps(manifest))
    pwa_as_package["artifacts"][0]["artifact_kind"] = "web-app"
    pwa_as_package["artifacts"][0]["format"] = "deb"\n    pwa_as_package["artifacts"][0]["package_format"] = "appimage"
    expect_invalid(manifest_schema, pwa_as_package, "PWA mislabeled as native package format")

    environment = load_json(CONTRACTS / "examples/environment-dependencies.json")
    bad_digest = json.loads(json.dumps(environment))
    bad_digest["dependencies"][0]["manifest_sha256"] = "not-a-digest"
    expect_invalid(environment_schema, bad_digest, "mutable/unverified package reference")

    print("BDFS package/environment contract validation passed (3 fixtures, APK ecosystem and PWA classification cases, 9 negative cases).")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, json.JSONDecodeError) as error:
        print(f"contract validation failed: {error}", file=sys.stderr)
        raise SystemExit(1)
