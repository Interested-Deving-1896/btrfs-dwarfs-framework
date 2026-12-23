"""Validate a portable application-project manifest and emit a safe build plan.

This contract tool is deliberately plan-only: it does not execute project code,
fetch sources, install packages, or activate runtime artifacts.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

SHA = re.compile(r"^[0-9a-f]{40}$")
PROJECT_TYPES = {"application", "library", "framework", "tool", "ide", "aggregate"}
BUILD_SYSTEMS = {"gnustep-make", "cmake", "meson", "autotools", "make", "cargo", "go", "npm", "python", "custom-adapter"}
DEPENDENCY_KINDS = {"build", "runtime", "test", "optional"}


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        raise ValueError("manifest must be a JSON object")
    for key in ("schema_version", "project_id", "name", "version", "project_type", "source", "license", "build"):
        if key not in doc:
            errors.append("missing required field: " + key)
    if errors:
        raise ValueError("; ".join(errors))
    if doc["schema_version"] != "1.0":
        errors.append("unsupported schema_version")
    if not isinstance(doc["project_id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", doc["project_id"]):
        errors.append("invalid project_id")
    if doc["project_type"] not in PROJECT_TYPES:
        errors.append("unsupported project_type")
    source = doc["source"]
    if not isinstance(source, dict) or not isinstance(source.get("repository"), str) or urlparse(source.get("repository", "")).scheme != "https":
        errors.append("source.repository must be an HTTPS URL")
    if not isinstance(source, dict) or not isinstance(source.get("revision"), str) or not SHA.fullmatch(source.get("revision", "")):
        errors.append("source.revision must be a full lowercase commit SHA")
    license_data = doc["license"]
    if not isinstance(license_data, dict) or not isinstance(license_data.get("expression"), str) or not license_data.get("expression"):
        errors.append("license.expression is required")
    build = doc["build"]
    if not isinstance(build, dict) or build.get("system") not in BUILD_SYSTEMS:
        errors.append("unsupported build.system")
    if isinstance(build, dict) and any(not isinstance(x, str) for x in build.get("targets", [])):
        errors.append("build.targets must contain strings")
    deps = doc.get("dependencies", [])
    if not isinstance(deps, list):
        errors.append("dependencies must be an array")
    else:
        for dep in deps:
            if not isinstance(dep, dict) or not dep.get("name") or dep.get("kind") not in DEPENDENCY_KINDS:
                errors.append("each dependency requires name and supported kind")
    if errors:
        raise ValueError("; ".join(errors))
    return doc


def build_plan(doc):
    validate(doc)
    return {
        "mode": "plan-only",
        "project_id": doc["project_id"],
        "source": doc["source"],
        "build_adapter": doc["build"].get("adapter") or doc["build"]["system"],
        "targets": doc["build"].get("targets", []),
        "dependencies": sorted(doc.get("dependencies", []), key=lambda x: (x["kind"], x["name"])),
        "license_expression": doc["license"]["expression"],
        "actions": ["verify-pinned-source", "resolve-isolated-toolchain", "build-in-sandbox",
                    "run-tests", "stage-install", "attest-artifacts"],
        "writes_performed": False,
        "network_access": False,
        "runtime_activation": False
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    args = parser.parse_args(argv)
    try:
        doc = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        print(json.dumps(build_plan(doc), indent=2, sort_keys=True))
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print("agnostic-app-project: " + str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
