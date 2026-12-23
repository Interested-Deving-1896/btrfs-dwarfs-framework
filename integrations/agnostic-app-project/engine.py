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


def _nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def validate(doc):
    if not isinstance(doc, dict):
        raise ValueError("manifest must be a JSON object")
    required = ("schema_version", "project_id", "name", "version", "project_type", "source", "license", "build")
    errors = ["missing required field: " + key for key in required if key not in doc]
    if errors:
        raise ValueError("; ".join(errors))

    if doc["schema_version"] != "1.0":
        errors.append("unsupported schema_version")
    if not isinstance(doc["project_id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", doc["project_id"]):
        errors.append("invalid project_id")
    for key in ("name", "version"):
        if not _nonempty_string(doc[key]):
            errors.append(key + " must be a non-empty string")
    if not isinstance(doc["project_type"], str) or doc["project_type"] not in PROJECT_TYPES:
        errors.append("unsupported project_type")

    source = doc["source"]
    if not isinstance(source, dict):
        errors.append("source must be an object")
        source = {}
    repository = source.get("repository")
    try:
        parsed = urlparse(repository) if isinstance(repository, str) else None
        valid_repository = bool(
            parsed and parsed.scheme == "https" and parsed.hostname
            and not parsed.username and not parsed.password
        )
    except ValueError:
        valid_repository = False
    if not valid_repository:
        errors.append("source.repository must be an HTTPS URL with a hostname and no embedded credentials")
    revision = source.get("revision")
    if not isinstance(revision, str) or not SHA.fullmatch(revision):
        errors.append("source.revision must be a full lowercase commit SHA")

    license_data = doc["license"]
    if not isinstance(license_data, dict) or not _nonempty_string(license_data.get("expression")):
        errors.append("license.expression must be a non-empty string")

    build = doc["build"]
    if not isinstance(build, dict) or not isinstance(build.get("system"), str) or build.get("system") not in BUILD_SYSTEMS:
        errors.append("unsupported build.system")
        build = {}
    if "adapter" in build and not _nonempty_string(build["adapter"]):
        errors.append("build.adapter must be a non-empty string")
    targets = build.get("targets", [])
    if not isinstance(targets, list) or any(not isinstance(x, str) for x in targets):
        errors.append("build.targets must be an array of strings")

    deps = doc.get("dependencies", [])
    if not isinstance(deps, list):
        errors.append("dependencies must be an array")
    else:
        for index, dep in enumerate(deps):
            if not isinstance(dep, dict):
                errors.append("dependencies[{}] must be an object".format(index))
                continue
            if not _nonempty_string(dep.get("name")) or not isinstance(dep.get("kind"), str) or dep.get("kind") not in DEPENDENCY_KINDS:
                errors.append("dependencies[{}] requires a non-empty name and supported kind".format(index))
            if "constraint" in dep and not isinstance(dep["constraint"], str):
                errors.append("dependencies[{}].constraint must be a string".format(index))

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
