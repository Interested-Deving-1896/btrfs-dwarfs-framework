#!/usr/bin/env python3
"""Validate BDFS package/environment schemas and synthetic contract fixtures."""

from __future__ import annotations

import hashlib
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
                if path.is_absolute() or ".." in path.parts or "\\\\" in child:
                    raise ValueError(f"{child_location}: unsafe relative path {child!r}")
            validate_relative_paths(child, child_location)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            validate_relative_paths(child, f"{location}[{index}]")


def expect_invalid(schema: dict, instance: dict, label: str) -> None:
    if Draft202012Validator(schema, format_checker=FormatChecker()).is_valid(instance):
        raise AssertionError(f"negative fixture unexpectedly passed: {label}")


def canonical_json_sha256(value: dict) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_handoff_contract(
    schema: dict, manifest_schema: dict, handoff: dict, label: str
) -> None:
    # Resolve the sibling schema locally; validation must never fetch a remote schema.
    resolved_schema = json.loads(json.dumps(schema))
    resolved_schema["properties"]["package_manifest"] = manifest_schema
    Draft202012Validator.check_schema(resolved_schema)
    errors = list(
        Draft202012Validator(resolved_schema, format_checker=FormatChecker()).iter_errors(handoff)
    )
    if errors:
        raise AssertionError(f"{label}: schema errors: " + "; ".join(error.message for error in errors))

    manifest = handoff["package_manifest"]
    if canonical_json_sha256(manifest) != handoff["manifest_sha256"]:
        raise AssertionError(f"{label}: package manifest digest mismatch")
    if handoff["producer"]["recipe_sha256"] != manifest["recipe"]["sha256"]:
        raise AssertionError(f"{label}: producer recipe digest does not match package manifest")

    artifact = handoff["artifact"]
    matches = [
        item for item in manifest["artifacts"]
        if item.get("path") == artifact["path"] and item.get("sha256") == artifact["sha256"]
    ]
    if len(matches) != 1:
        raise AssertionError(f"{label}: handoff artifact must match exactly one manifest artifact")
    manifest_artifact = matches[0]
    for field in ("format", "architecture", "abi", "size_bytes"):
        if manifest_artifact.get(field) != artifact.get(field):
            raise AssertionError(f"{label}: artifact {field} mismatch")
    target_fields = {
        "os": "target_os",
        "distribution": "distribution",
        "release": "distribution_release",
        "architecture": "architecture",
        "abi": "abi",
        "libc": "libc",
    }
    for target_field, artifact_field in target_fields.items():
        if manifest_artifact.get(artifact_field) != handoff["target"].get(target_field):
            raise AssertionError(f"{label}: target {target_field} mismatch")
    validate_relative_paths(handoff)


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
    pwa_as_package["artifacts"][0]["format"] = "deb"
    pwa_as_package["artifacts"][0]["package_format"] = "appimage"
    expect_invalid(manifest_schema, pwa_as_package, "PWA mislabeled as native package format")

    environment = load_json(CONTRACTS / "examples/environment-dependencies.json")
    bad_digest = json.loads(json.dumps(environment))
    bad_digest["dependencies"][0]["manifest_sha256"] = "not-a-digest"
    expect_invalid(environment_schema, bad_digest, "mutable/unverified package reference")

    handoff_schema = load_json(CONTRACTS / "bdfs-store-handoff.schema.json")
    handoff_path = CONTRACTS / "examples/kport-bdfs-store-handoff.json"
    handoff = load_json(handoff_path)
    validate_handoff_contract(handoff_schema, manifest_schema, handoff, "positive KPort/BDFS Store handoff")

    bad_manifest_digest = json.loads(json.dumps(handoff))
    bad_manifest_digest["manifest_sha256"] = "0" * 64
    try:
        validate_handoff_contract(handoff_schema, manifest_schema, bad_manifest_digest, "bad manifest digest")
    except AssertionError:
        pass
    else:
        raise AssertionError("tampered manifest digest unexpectedly passed")

    bad_artifact_digest = json.loads(json.dumps(handoff))
    bad_artifact_digest["artifact"]["sha256"] = "0" * 64
    try:
        validate_handoff_contract(handoff_schema, manifest_schema, bad_artifact_digest, "bad artifact digest")
    except AssertionError:
        pass
    else:
        raise AssertionError("unbound artifact digest unexpectedly passed")

    bad_target = json.loads(json.dumps(handoff))
    bad_target["target"]["architecture"] = "aarch64"
    try:
        validate_handoff_contract(handoff_schema, manifest_schema, bad_target, "target mismatch")
    except AssertionError:
        pass
    else:
        raise AssertionError("target tuple mismatch unexpectedly passed")

    bad_recipe_digest = json.loads(json.dumps(handoff))
    bad_recipe_digest["producer"]["recipe_sha256"] = "0" * 64
    try:
        validate_handoff_contract(handoff_schema, manifest_schema, bad_recipe_digest, "recipe mismatch")
    except AssertionError:
        pass
    else:
        raise AssertionError("producer recipe mismatch unexpectedly passed")

    print("BDFS package/environment contract validation passed (3 base fixtures, APK/PWA cases, and KPort-to-Store handoff with 4 negative conformance cases).")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, json.JSONDecodeError) as error:
        print(f"contract validation failed: {error}", file=sys.stderr)
        raise SystemExit(1)
