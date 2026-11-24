#!/usr/bin/env python3
"""Validate the read-only BDFS integration inventory against Git submodule pins."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "integrations/registry/integrations.json"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
ALLOWED_KINDS = {"upstream-source", "bdfs-adapter", "interface", "build-tool", "artifact-feeder"}
ALLOWED_LICENSE = {"verified", "unverified", "not-applicable"}
ALLOWED_PROVENANCE = {"verified", "unverified", "incomplete"}
ALLOWED_LIFECYCLE = {"active", "candidate", "deprecated", "quarantined", "inventory-only"}
ALLOWED_ADAPTER_OWNERS = {"bdfs", "upstream", "shared", "not-applicable"}
ALLOWED_SOURCE_HOSTS = {"github.com", "gitlab.com"}


def gitlinks_from_tree(root: Path = ROOT) -> dict[str, str]:
    result = subprocess.run(
        ["git", "ls-tree", "-r", "HEAD"], cwd=root, check=True,
        text=True, capture_output=True,
    )
    pins: dict[str, str] = {}
    for line in result.stdout.splitlines():
        metadata, path = line.split("\t", 1)
        mode, object_type, sha = metadata.split()
        if mode == "160000" and object_type == "commit":
            pins[path] = sha
    return pins


def validate_document(document: dict, gitlinks: dict[str, str] | None = None) -> list[str]:
    errors: list[str] = []
    if document.get("schema_version") != "1.0.0":
        errors.append("schema_version must be 1.0.0")
    if document.get("registry_id") != "bdfs-integrations":
        errors.append("registry_id must be bdfs-integrations")
    authority = document.get("authority")
    if not isinstance(authority, dict) or authority.get("repository") != "Interested-Deving-1896/btrfs-dwarfs-framework" or authority.get("mode") != "read-only-inventory":
        errors.append("authority must identify the BDFS repository and read-only-inventory mode")
    elif not isinstance(authority.get("branch"), str) or not authority["branch"].strip():
        errors.append("authority.branch must be a non-empty string")
    entries = document.get("entries")
    if not isinstance(entries, list):
        return errors + ["entries must be an array"]

    seen_ids: set[str] = set()
    seen_paths: set[str] = set()
    declared_pins: dict[str, str] = {}
    for index, entry in enumerate(entries):
        prefix = f"entries[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{prefix} must be an object")
            continue
        entry_id = entry.get("id")
        if not isinstance(entry_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", entry_id):
            errors.append(f"{prefix}.id is invalid")
        elif entry_id in seen_ids:
            errors.append(f"duplicate integration id: {entry_id}")
        else:
            seen_ids.add(entry_id)

        if entry.get("kind") not in ALLOWED_KINDS:
            errors.append(f"{prefix}.kind is invalid")
        ownership = entry.get("ownership")
        if not isinstance(ownership, dict) or ownership.get("registry") != "bdfs":
            errors.append(f"{prefix}.ownership must identify BDFS as registry owner")
        elif ownership.get("adapter") not in ALLOWED_ADAPTER_OWNERS:
            errors.append(f"{prefix}.ownership.adapter is invalid")

        source = entry.get("source")
        if not isinstance(source, dict):
            errors.append(f"{prefix}.source must be an object")
            source = {}
        url = source.get("canonical_url")
        parsed = urlparse(url) if isinstance(url, str) else None
        if not parsed or parsed.scheme != "https" or parsed.netloc not in ALLOWED_SOURCE_HOSTS:
            errors.append(f"{prefix}.source.canonical_url must be an HTTPS GitHub or GitLab URL")
        host = source.get("host")
        if host not in ALLOWED_SOURCE_HOSTS or (parsed and parsed.netloc in ALLOWED_SOURCE_HOSTS and host != parsed.netloc):
            errors.append(f"{prefix}.source.host must match the canonical URL host")
        revision = source.get("revision")
        if not isinstance(revision, str) or not SHA_RE.fullmatch(revision):
            errors.append(f"{prefix}.source.revision must be a full 40-character commit SHA")

        checkout = entry.get("checkout")
        if not isinstance(checkout, dict):
            errors.append(f"{prefix}.checkout must be an object")
            checkout = {}
        path = checkout.get("path")
        if not isinstance(path, str) or not path.startswith("integrations/") or ".." in Path(path).parts:
            errors.append(f"{prefix}.checkout.path must be a safe integrations/ path")
        elif path in seen_paths:
            errors.append(f"duplicate checkout path: {path}")
        else:
            seen_paths.add(path)
            declared_pins[path] = checkout.get("gitlink_sha", "")
        gitlink_sha = checkout.get("gitlink_sha")
        if not isinstance(gitlink_sha, str) or not SHA_RE.fullmatch(gitlink_sha):
            errors.append(f"{prefix}.checkout.gitlink_sha must be a full 40-character commit SHA")
        elif revision != gitlink_sha:
            errors.append(f"{prefix}: source revision and gitlink SHA must match for pinned submodule inventory")

        license_data = entry.get("license")
        if not isinstance(license_data, dict) or license_data.get("status") not in ALLOWED_LICENSE:
            errors.append(f"{prefix}.license.status is invalid or missing")
        provenance = entry.get("provenance")
        if not isinstance(provenance, dict) or provenance.get("status") not in ALLOWED_PROVENANCE:
            errors.append(f"{prefix}.provenance.status is invalid or missing")
        if entry.get("lifecycle") not in ALLOWED_LIFECYCLE:
            errors.append(f"{prefix}.lifecycle is invalid")

        adapter_path = entry.get("adapter_path")
        if adapter_path is not None and (not isinstance(adapter_path, str) or not adapter_path.startswith("integrations/") or ".." in Path(adapter_path).parts):
            errors.append(f"{prefix}.adapter_path must be null or a safe integrations/ path")

    if gitlinks is not None:
        for path, sha in declared_pins.items():
            actual = gitlinks.get(path)
            if actual is None:
                errors.append(f"registry path is not a Git submodule: {path}")
            elif actual != sha:
                errors.append(f"gitlink SHA mismatch for {path}: registry={sha}, tree={actual}")
    return errors


def main() -> int:
    manifest_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_MANIFEST
    try:
        document = json.loads(manifest_path.read_text(encoding="utf-8"))
        errors = validate_document(document, gitlinks_from_tree())
    except (OSError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"Validated {len(document['entries'])} BDFS integration records against Git submodule pins.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
