#!/usr/bin/env python3
"""Offline validation and fixture-only fake-builder contract for BDFS ARPE."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
GIT_SHA_RE = re.compile(r"^([0-9a-f]{40}|[0-9a-f]{64})$")
JOB_ID_RE = re.compile(r"^[a-z0-9][a-z0-9.-]{2,63}$")
RECIPE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")


def _is_digest(value: Any, pattern: re.Pattern[str]) -> bool:
    return isinstance(value, str) and bool(pattern.fullmatch(value))


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _safe_relative(value: Any) -> bool:
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    path = Path(value)
    return not path.is_absolute() and all(part not in ("", ".", "..") for part in path.parts)


def validate_job(job: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(job, dict):
        return ["job must be a JSON object"]
    required = {"schema_version", "job_id", "mode", "execution_authorized", "source",
                "recipe", "target", "toolchain", "isolation", "resource_limits"}
    if set(job) != required:
        errors.append("job must contain exactly the v1 contract fields")
    if isinstance(job.get("schema_version"), bool) or job.get("schema_version") != 1:
        errors.append("schema_version must be integer 1")
    if not isinstance(job.get("job_id"), str) or not JOB_ID_RE.fullmatch(job["job_id"]):
        errors.append("job_id must be a stable lowercase identifier")
    if job.get("mode") != "fake-builder-contract":
        errors.append("only fake-builder-contract mode is accepted by v1")
    if job.get("execution_authorized") is not False:
        errors.append("execution_authorized must be false")
    source = job.get("source")
    if not isinstance(source, dict):
        errors.append("source must be an object")
    else:
        if set(source) != {"repository", "commit", "tree_sha", "source_manifest_sha256"}:
            errors.append("source must contain exactly repository, commit, tree_sha and source_manifest_sha256")
        repository = source.get("repository")
        if not _nonempty(repository):
            errors.append("source.repository is required")
        else:
            parsed = urlsplit(repository)
            if parsed.scheme not in {"https", "ssh", "file"} or parsed.username or parsed.password:
                errors.append("source.repository must use https, ssh or file without embedded credentials")
            elif parsed.scheme != "file" and not parsed.hostname:
                errors.append("source.repository must include a host")
        if not _is_digest(source.get("commit"), GIT_SHA_RE):
            errors.append("source.commit must be a full 40- or 64-character lowercase Git SHA")
        if not _is_digest(source.get("tree_sha"), GIT_SHA_RE):
            errors.append("source.tree_sha must be a full 40- or 64-character lowercase Git tree SHA")
        if not _is_digest(source.get("source_manifest_sha256"), SHA256_RE):
            errors.append("source.source_manifest_sha256 must be a SHA-256 digest")
    recipe = job.get("recipe")
    if not isinstance(recipe, dict):
        errors.append("recipe must be an object")
    else:
        if set(recipe) != {"id", "version", "sha256"}:
            errors.append("recipe must contain exactly id, version and sha256")
        if not isinstance(recipe.get("id"), str) or not RECIPE_ID_RE.fullmatch(recipe["id"]):
            errors.append("recipe.id must be a stable lowercase identifier")
        if not _nonempty(recipe.get("version")):
            errors.append("recipe.version is required")
        if not _is_digest(recipe.get("sha256"), SHA256_RE):
            errors.append("recipe.sha256 must be a SHA-256 digest")
    target = job.get("target")
    target_fields = {"triple", "os", "architecture", "abi", "libc"}
    if not isinstance(target, dict) or set(target) != target_fields:
        errors.append("target must declare triple, os, architecture, abi and libc")
    elif any(not _nonempty(target.get(field)) for field in target_fields):
        errors.append("every target field must be a non-empty string")
    toolchain = job.get("toolchain")
    if not isinstance(toolchain, dict) or set(toolchain) != {"name", "version", "sha256"}:
        errors.append("toolchain must declare name, version and sha256")
    else:
        if not _nonempty(toolchain.get("name")) or not _nonempty(toolchain.get("version")):
            errors.append("toolchain name and version are required")
        if not _is_digest(toolchain.get("sha256"), SHA256_RE):
            errors.append("toolchain.sha256 must be a SHA-256 digest")
    isolation = job.get("isolation")
    expected_isolation = {"sandbox": "fixture-only", "network": False,
                          "secrets": "none", "host_writes": False}
    if isolation != expected_isolation:
        errors.append("isolation must be fixture-only with network, secrets and host writes disabled")
    limits = job.get("resource_limits")
    if not isinstance(limits, dict) or set(limits) != {"timeout_seconds", "memory_mb", "disk_mb"}:
        errors.append("resource_limits must declare timeout_seconds, memory_mb and disk_mb")
    elif any(not _positive_int(limits.get(field)) for field in limits):
        errors.append("all resource limits must be positive integers")
    return errors


def validate_artifact_manifest(manifest: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["artifact manifest must be a JSON object"]
    required = {"schema_version", "artifact_id", "job_id", "source", "recipe", "target",
                "builder", "outputs", "qualification", "signing", "publication"}
    if set(manifest) != required:
        errors.append("artifact manifest must contain exactly the v1 contract fields")
    if isinstance(manifest.get("schema_version"), bool) or manifest.get("schema_version") != 1:
        errors.append("schema_version must be integer 1")
    if not _nonempty(manifest.get("artifact_id")):
        errors.append("artifact_id is required")
    if not isinstance(manifest.get("job_id"), str) or not JOB_ID_RE.fullmatch(manifest["job_id"]):
        errors.append("job_id must be a stable lowercase identifier")
    source = manifest.get("source")
    source_fields = {"repository", "commit", "tree_sha", "source_manifest_sha256", "inventory_sha256"}
    if not isinstance(source, dict) or set(source) != source_fields:
        errors.append("artifact source provenance fields are incomplete")
    else:
        repository = source.get("repository")
        if not _nonempty(repository):
            errors.append("artifact source.repository is required")
        else:
            parsed = urlsplit(repository)
            if parsed.scheme not in {"https", "ssh", "file"} or parsed.username or parsed.password:
                errors.append("artifact source.repository must not contain embedded credentials")
            elif parsed.scheme != "file" and not parsed.hostname:
                errors.append("artifact source.repository must include a host")
        for field in ("commit", "tree_sha"):
            if not _is_digest(source.get(field), GIT_SHA_RE):
                errors.append(f"artifact source.{field} must be a full Git SHA")
        for field in ("source_manifest_sha256", "inventory_sha256"):
            if not _is_digest(source.get(field), SHA256_RE):
                errors.append(f"artifact source.{field} must be a SHA-256 digest")
    recipe = manifest.get("recipe")
    if not isinstance(recipe, dict) or set(recipe) != {"id", "version", "sha256"}:
        errors.append("artifact recipe fields are incomplete")
    elif (not isinstance(recipe.get("id"), str) or not RECIPE_ID_RE.fullmatch(recipe["id"])
          or not _nonempty(recipe.get("version")) or not _is_digest(recipe.get("sha256"), SHA256_RE)):
        errors.append("artifact recipe identity or digest is invalid")
    target = manifest.get("target")
    target_fields = {"triple", "os", "architecture", "abi", "libc"}
    if not isinstance(target, dict) or set(target) != target_fields or any(not _nonempty(target.get(x)) for x in target_fields):
        errors.append("artifact target tuple is incomplete")
    builder = manifest.get("builder")
    expected_builder = {"kind": "fake", "version": "fixture-v1", "sandbox": "fixture-only",
                        "network": False, "secrets": "none", "host_writes": False}
    if builder != expected_builder:
        errors.append("builder must be the fixture-only fake builder with no network, secrets or host writes")
    outputs = manifest.get("outputs")
    if not isinstance(outputs, list) or not outputs:
        errors.append("outputs must be a non-empty array")
    else:
        seen: set[str] = set()
        for index, output in enumerate(outputs):
            if not isinstance(output, dict) or set(output) != {"path", "size_bytes", "sha256"}:
                errors.append(f"outputs[{index}] must contain path, size_bytes and sha256")
                continue
            path = output.get("path")
            if not _safe_relative(path):
                errors.append(f"outputs[{index}].path must be a safe relative path")
            elif path in seen:
                errors.append(f"outputs[{index}].path is duplicated")
            if isinstance(path, str):
                seen.add(path)
            size = output.get("size_bytes")
            if not isinstance(size, int) or isinstance(size, bool) or size < 0:
                errors.append(f"outputs[{index}].size_bytes must be a non-negative integer")
            if not _is_digest(output.get("sha256"), SHA256_RE):
                errors.append(f"outputs[{index}].sha256 must be a SHA-256 digest")
    if manifest.get("qualification") != {"status": "fixture_only", "release_eligible": False}:
        errors.append("fixture artifacts must remain explicitly ineligible for release")
    if manifest.get("signing") != "not_performed":
        errors.append("fixture artifacts must not claim signing")
    if manifest.get("publication") != "not_performed":
        errors.append("fixture artifacts must not claim publication")
    return errors


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inventory_source(source_root: Path) -> tuple[list[dict[str, Any]], str]:
    if source_root.is_symlink():
        raise ValueError("source_root must not be a symlink")
    root = source_root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("source_root must be a directory")
    files: list[dict[str, Any]] = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"source tree contains a symlink: {path.relative_to(root).as_posix()}")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f"source tree contains a special entry: {path.relative_to(root).as_posix()}")
        rel = path.relative_to(root).as_posix()
        files.append({"path": rel, "size_bytes": path.stat().st_size, "sha256": _sha256_file(path)})
    if not files:
        raise ValueError("source tree contains no regular files")
    payload = json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return files, hashlib.sha256(payload).hexdigest()


def fake_build(job: dict[str, Any], source_root: Path, artifact_root: Path) -> dict[str, Any]:
    """Produce a deterministic fixture artifact; this is not a compiler or real build."""
    errors = validate_job(job)
    if errors:
        raise ValueError("; ".join(errors))
    source_files, inventory_digest = inventory_source(source_root)
    if artifact_root.exists() or artifact_root.is_symlink():
        raise ValueError("artifact_root must not already exist")
    temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
    parent = artifact_root.parent.resolve(strict=True)
    try:
        parent.relative_to(temp_root)
    except ValueError as exc:
        raise ValueError("fake-builder output must remain below the system temporary directory") from exc
    artifact_root.mkdir(parents=False, exist_ok=False)
    output_payload = {
        "fixture_only": True,
        "job_id": job["job_id"],
        "source_inventory_sha256": inventory_digest,
        "source_file_count": len(source_files),
        "recipe_sha256": job["recipe"]["sha256"],
        "target": job["target"],
    }
    output_bytes = (json.dumps(output_payload, sort_keys=True, indent=2) + "\n").encode("utf-8")
    output_path = artifact_root / "fixture-output.json"
    output_path.write_bytes(output_bytes)
    manifest = {
        "schema_version": 1,
        "artifact_id": "arpe-fixture-" + job["job_id"],
        "job_id": job["job_id"],
        "source": {
            **job["source"],
            "inventory_sha256": inventory_digest,
        },
        "recipe": job["recipe"],
        "target": job["target"],
        "builder": {
            "kind": "fake",
            "version": "fixture-v1",
            "sandbox": "fixture-only",
            "network": False,
            "secrets": "none",
            "host_writes": False,
        },
        "outputs": [{
            "path": "fixture-output.json",
            "size_bytes": len(output_bytes),
            "sha256": hashlib.sha256(output_bytes).hexdigest(),
        }],
        "qualification": {"status": "fixture_only", "release_eligible": False},
        "signing": "not_performed",
        "publication": "not_performed",
    }
    errors = validate_artifact_manifest(manifest)
    if errors:
        raise ValueError("; ".join(errors))
    (artifact_root / "artifact-manifest.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def _safe_output_path(root: Path, relative: str) -> Path:
    if not _safe_relative(relative):
        raise ValueError("artifact output path is not a safe relative path")
    current = root
    for part in Path(relative).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("artifact output path contains a symlink")
        try:
            current.resolve(strict=False).relative_to(root)
        except ValueError as exc:
            raise ValueError("artifact output path escapes the artifact root") from exc
    return current


def verify_artifact_manifest(manifest: dict[str, Any], artifact_root: Path) -> list[str]:
    errors = validate_artifact_manifest(manifest)
    if errors:
        return errors
    if artifact_root.is_symlink():
        return ["artifact_root must not be a symlink"]
    try:
        root = artifact_root.resolve(strict=True)
    except OSError:
        return ["artifact_root does not exist or cannot be resolved"]
    if not root.is_dir():
        return ["artifact_root must be a directory"]
    manifest_path = root / "artifact-manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        errors.append("persisted artifact-manifest.json is missing or unsafe")
    else:
        try:
            persisted = json.loads(manifest_path.read_text(encoding="utf-8"))
            if persisted != manifest:
                errors.append("persisted artifact manifest differs from the supplied manifest")
        except (OSError, json.JSONDecodeError):
            errors.append("persisted artifact manifest is unreadable or invalid")
    expected = {item["path"]: item for item in manifest["outputs"]}
    actual: set[str] = set()
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            errors.append(f"artifact contains a symlink: {path.relative_to(root).as_posix()}")
            continue
        if path.is_dir():
            continue
        if not path.is_file():
            errors.append(f"artifact contains a special entry: {path.relative_to(root).as_posix()}")
            continue
        rel = path.relative_to(root).as_posix()
        if rel == "artifact-manifest.json":
            continue
        actual.add(rel)
    if actual != set(expected):
        errors.append("artifact file set does not match the manifest output list")
    for rel, item in expected.items():
        try:
            path = _safe_output_path(root, rel)
        except ValueError as exc:
            errors.append(f"artifact output is unsafe: {rel}: {exc}")
            continue
        if not path.is_file():
            errors.append(f"artifact output is missing or unsafe: {rel}")
            continue
        if path.stat().st_size != item["size_bytes"]:
            errors.append(f"artifact output size mismatch: {rel}")
        if _sha256_file(path) != item["sha256"]:
            errors.append(f"artifact output SHA-256 mismatch: {rel}")
    return errors


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    job_parser = sub.add_parser("validate-job")
    job_parser.add_argument("path", type=Path)
    artifact_parser = sub.add_parser("validate-artifact")
    artifact_parser.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    try:
        value = _load_json(args.path)
        errors = validate_job(value) if args.command == "validate-job" else validate_artifact_manifest(value)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"arpe-contract: cannot read input: {exc}", file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print("ERROR: " + error, file=sys.stderr)
        return 1
    print("arpe-contract: valid fixture-only contract")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
