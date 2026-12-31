#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only Cargo workspace inspection and deterministic ARPE release planning.

This is the first ARPE slice: it inspects pinned Rust inputs and emits a plan.
It does not invoke Cargo, execute build.rs/proc macros, access the network, write
into the source tree, create BDFS artifacts, or publish releases.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

GIT_COMMIT = re.compile(r"[0-9a-f]{40}$")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_toml(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as stream:
            value = tomllib.load(stream)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ValueError(f"cannot parse {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a TOML table")
    return value


def assert_source_path(root: Path, path: Path, description: str) -> Path:
    """Resolve an inspected path while rejecting symlinks and root escapes."""
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"{description} is outside the source root") from exc
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"{description} must not contain symlinks")
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(root)
    except (OSError, ValueError) as exc:
        raise ValueError(f"{description} is missing or escapes the source root") from exc
    return resolved


def workspace_manifests(root: Path, manifest: dict[str, Any]) -> list[Path]:
    workspace = manifest.get("workspace", {})
    members = workspace.get("members", []) if isinstance(workspace, dict) else []
    if not isinstance(members, list) or not all(isinstance(x, str) for x in members):
        raise ValueError("[workspace].members must be an array of strings")
    candidates: set[Path] = set()
    if isinstance(manifest.get("package"), dict) and manifest["package"].get("name"):
        candidates.add(root / "Cargo.toml")
    for pattern in members:
        rel = Path(pattern)
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError(f"unsafe workspace member pattern: {pattern!r}")
        for match in root.glob(pattern):
            resolved = assert_source_path(root, match, f"workspace member {pattern!r}")
            cargo_toml = resolved / "Cargo.toml"
            if cargo_toml.exists() or cargo_toml.is_symlink():
                cargo_toml = assert_source_path(root, cargo_toml, f"workspace manifest {cargo_toml}")
                if cargo_toml.is_file():
                    candidates.add(cargo_toml)
    if not candidates:
        raise ValueError("no Cargo package/workspace members found")
    return sorted(candidates, key=lambda p: p.relative_to(root).as_posix())


def dependency_tables(manifest: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    found: list[tuple[str, dict[str, Any]]] = []
    for section in ("dependencies", "dev-dependencies", "build-dependencies"):
        table = manifest.get(section, {})
        if isinstance(table, dict):
            found.extend((f"{section}.{name}", value if isinstance(value, dict) else {})
                         for name, value in table.items())
    targets = manifest.get("target", {})
    if isinstance(targets, dict):
        for target, target_table in targets.items():
            if not isinstance(target_table, dict):
                continue
            for section in ("dependencies", "dev-dependencies", "build-dependencies"):
                table = target_table.get(section, {})
                if isinstance(table, dict):
                    found.extend((f"target.{target}.{section}.{name}",
                                  value if isinstance(value, dict) else {})
                                 for name, value in table.items())
    return found


def inspect_project(source: Path, target: str) -> dict[str, Any]:
    root = source.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("source must be a directory")
    root_manifest_path = root / "Cargo.toml"
    if not root_manifest_path.exists() and not root_manifest_path.is_symlink():
        raise ValueError("source root has no Cargo.toml")
    root_manifest_path = assert_source_path(root, root_manifest_path, "root Cargo.toml")
    if not root_manifest_path.is_file():
        raise ValueError("source root Cargo.toml is not a regular file")
    root_manifest = read_toml(root_manifest_path)
    packages = workspace_manifests(root, root_manifest)
    lock_path = root / "Cargo.lock"
    if lock_path.exists() or lock_path.is_symlink():
        lock_path = assert_source_path(root, lock_path, "Cargo.lock")
    toolchain_path = None
    for candidate in (root / "rust-toolchain.toml", root / "rust-toolchain"):
        if candidate.exists() or candidate.is_symlink():
            candidate = assert_source_path(root, candidate, candidate.name)
            if candidate.is_file():
                toolchain_path = candidate
                break

    blockers: list[str] = []
    warnings: list[str] = []
    inputs: list[dict[str, str]] = []
    crates: list[dict[str, Any]] = []
    git_dependencies: list[str] = []

    for path in sorted(set([root_manifest_path, *packages])):
        rel = path.relative_to(root).as_posix()
        inputs.append({"path": rel, "sha256": sha256_file(path)})
        doc = root_manifest if path == root_manifest_path else read_toml(path)
        package = doc.get("package", {})
        if isinstance(package, dict) and package.get("name"):
            crates.append({
                "manifest": rel,
                "name": package.get("name"),
                "version": package.get("version"),
                "edition": package.get("edition"),
            })
        for dep_name, dep in dependency_tables(doc):
            if "git" in dep:
                git_dependencies.append(dep_name)
                if not dep.get("rev") and not dep.get("tag") and not dep.get("branch"):
                    warnings.append(f"{rel}:{dep_name}: git dependency has no explicit rev/tag/branch; verify Cargo.lock pin")

    lock_packages: list[dict[str, Any]] = []
    if not lock_path.is_file():
        blockers.append("Cargo.lock is missing; reproducible release planning requires a committed lockfile")
    else:
        inputs.append({"path": "Cargo.lock", "sha256": sha256_file(lock_path)})
        lock = read_toml(lock_path)
        lock_packages = lock.get("package", [])
        if not isinstance(lock_packages, list):
            blockers.append("Cargo.lock package table is malformed")
            lock_packages = []
        for package in lock_packages:
            if not isinstance(package, dict):
                blockers.append("Cargo.lock contains a malformed package record")
                continue
            source_value = package.get("source", "")
            if isinstance(source_value, str) and source_value.startswith("registry+") and not package.get("checksum"):
                blockers.append(f"registry package lacks checksum: {package.get('name', '<unknown>')}")
            if isinstance(source_value, str) and source_value.startswith("git+") and not GIT_COMMIT.search(source_value):
                blockers.append(f"git package source is not commit-pinned: {package.get('name', '<unknown>')}")

    toolchain: dict[str, Any] | None = None
    if toolchain_path is None:
        blockers.append("Rust toolchain is not pinned by rust-toolchain.toml or rust-toolchain")
    elif toolchain_path.name == "rust-toolchain.toml":
        toolchain_doc = read_toml(toolchain_path)
        toolchain = toolchain_doc.get("toolchain", {})
        if not isinstance(toolchain, dict) or not isinstance(toolchain.get("channel"), str):
            blockers.append("rust-toolchain.toml must declare toolchain.channel")
            toolchain = {}
        else:
            channel = toolchain["channel"]
            if channel in ("stable", "beta", "nightly") or re.fullmatch(r"(stable|beta|nightly)-\d{4}-\d{2}-\d{2}", channel):
                blockers.append(f"toolchain channel is not an immutable release pin: {channel}")
        inputs.append({"path": toolchain_path.name, "sha256": sha256_file(toolchain_path)})
    else:
        channel = toolchain_path.read_text(encoding="utf-8").strip()
        toolchain = {"channel": channel}
        if not channel or channel in ("stable", "beta", "nightly"):
            blockers.append("rust-toolchain must name an exact toolchain version or dated channel")
        inputs.append({"path": toolchain_path.name, "sha256": sha256_file(toolchain_path)})

    if not target or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", target):
        blockers.append("an explicit valid Rust target triple is required")

    inputs.sort(key=lambda item: item["path"])
    input_digest = hashlib.sha256(json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "schema_version": "1.0",
        "engine": "ARPE",
        "operation": "inspect-plan",
        "plan_only": True,
        "execution_enabled": False,
        "publication_enabled": False,
        "source_root": ".",
        "target": target,
        "inputs": inputs,
        "input_set_sha256": input_digest,
        "crates": crates,
        "lockfile_package_count": len(lock_packages),
        "git_dependencies": sorted(set(git_dependencies)),
        "toolchain": toolchain,
        "blockers": sorted(set(blockers)),
        "warnings": sorted(set(warnings)),
        "status": "ready-for-build-qualification" if not blockers else "blocked",
        "next_stage": "build-qualification-requires-a-separate-authorized-executor" if not blockers else "resolve-blockers-and-rerun-inspect",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="local, immutable source snapshot")
    parser.add_argument("--target", required=True, help="explicit Rust target triple")
    args = parser.parse_args(argv)
    try:
        plan = inspect_project(args.source, args.target)
        sys.stdout.write(json.dumps(plan, indent=2, sort_keys=True) + "\n")
    except (OSError, ValueError) as exc:
        print(f"arpe-inspect: {exc}", file=sys.stderr)
        return 2
    return 0 if plan["status"] == "ready-for-build-qualification" else 1


if __name__ == "__main__":
    raise SystemExit(main())
