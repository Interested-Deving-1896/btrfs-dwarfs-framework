#!/usr/bin/env python3
"""Compose an offline KDE-style metapackage from independently eligible BDFS packages."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

NAMESPACE = "Meta Mirror BDFS Blended Namespace"
PACKAGE_FORMAT = "bdfs-meta-mirror-package-v1"
METAPACKAGE_FORMAT = "bdfs-meta-mirror-metapackage-v1"
HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def load_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: manifest must be a JSON object")
    return value


def expected_package_id(manifest: dict[str, Any]) -> str:
    repository = manifest.get("repository") if isinstance(manifest.get("repository"), dict) else {}
    identity = {
        "repository": repository.get("canonical_url"),
        "source_revision": manifest.get("source_revision"),
        "assembly_sha256": manifest.get("assembly_sha256"),
        "full_pipeline_run_id": manifest.get("full_pipeline_run_id"),
        "mirror_run_id": manifest.get("mirror_run_id"),
        "rust_artifact_sha256": manifest.get("rust_artifact_sha256"),
        "format": PACKAGE_FORMAT,
    }
    return sha256(canonical_json(identity))


def validate_component(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if manifest.get("schema_version") != 1:
        errors.append("unsupported package schema_version")
    if manifest.get("format") != PACKAGE_FORMAT:
        errors.append("wrong component package format")
    if manifest.get("namespace") != NAMESPACE:
        errors.append("component package namespace mismatch")
    if manifest.get("status") != "eligible":
        errors.append("component package is not eligible")
    repository = manifest.get("repository") if isinstance(manifest.get("repository"), dict) else {}
    if repository.get("provider") not in {"github", "gitlab"}:
        errors.append("repository provider must be github or gitlab")
    for field in ("owner", "name", "canonical_url"):
        if not isinstance(repository.get(field), str) or not repository[field].strip():
            errors.append(f"repository identity missing: {field}")
    if isinstance(repository.get("canonical_url"), str) and not repository["canonical_url"].startswith("https://"):
        errors.append("canonical repository URL must use HTTPS")
    revision = manifest.get("source_revision")
    if not isinstance(revision, str) or not HEX40.fullmatch(revision):
        errors.append("source_revision is not a full commit SHA")
    for field in ("assembly_sha256", "rust_artifact_sha256"):
        value = manifest.get(field)
        if not isinstance(value, str) or not HEX64.fullmatch(value):
            errors.append(f"{field} is missing or invalid")
    for field in ("full_pipeline_run_id", "mirror_run_id"):
        if not isinstance(manifest.get(field), str) or not manifest[field].strip():
            errors.append(f"{field} is missing")
    trust = manifest.get("trust") if isinstance(manifest.get("trust"), dict) else {}
    if trust.get("status") != "verified" or not trust.get("verifier_id"):
        errors.append("trusted evidence verifier result is missing")
    statement = trust.get("statement_sha256")
    if not isinstance(statement, str) or not HEX64.fullmatch(statement):
        errors.append("trusted statement digest is missing or invalid")
    publication = manifest.get("publication") if isinstance(manifest.get("publication"), dict) else {}
    if publication.get("published") is not False or publication.get("namespace_mutated") is not False or publication.get("provider_write") is not False:
        errors.append("component package publication/mutation flags must all be false")
    merge = manifest.get("merge") if isinstance(manifest.get("merge"), dict) else {}
    if merge.get("requested") is not False or merge.get("authorized") is not False:
        errors.append("component package merge flags must both be false")
    package_id = manifest.get("package_id")
    if not isinstance(package_id, str) or not HEX64.fullmatch(package_id):
        errors.append("package_id is missing or invalid")
    elif package_id != expected_package_id(manifest):
        errors.append("package_id does not match canonical source/provenance identity")
    return sorted(set(errors))


def compose(
    manifests: list[dict[str, Any]], collection_id: str, display_name: str,
    summary: str = "", architectures: list[str] | None = None,
    editions: list[str] | None = None, runtimes: list[str] | None = None,
) -> dict[str, Any]:
    if not re.fullmatch(r"[a-z0-9]+(?:[.-][a-z0-9]+)*", collection_id):
        raise ValueError("collection_id must be a lowercase dotted/dashed identifier")
    if not display_name.strip():
        raise ValueError("display_name must be non-empty")
    if not manifests:
        raise ValueError("at least one component package is required")
    for index, manifest in enumerate(manifests):
        errors = validate_component(manifest)
        if errors:
            raise ValueError(f"component[{index}] rejected: " + "; ".join(errors))
    ids = [m["package_id"] for m in manifests]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate component package_id")
    components = sorted(
        [{"package_id": m["package_id"], "canonical_repository": m["repository"]["canonical_url"],
          "source_revision": m["source_revision"]} for m in manifests],
        key=lambda item: item["package_id"],
    )
    component_digest = sha256(canonical_json(components))
    meta_identity = {
        "collection_id": collection_id, "namespace": NAMESPACE,
        "component_set_sha256": component_digest, "format": METAPACKAGE_FORMAT,
    }
    metapackage_id = sha256(canonical_json(meta_identity))
    return {
        "schema_version": 1,
        "format": METAPACKAGE_FORMAT,
        "metapackage_id": metapackage_id,
        "namespace": NAMESPACE,
        "collection_id": collection_id,
        "display_name": display_name,
        "summary": summary,
        "components": components,
        "component_set_sha256": component_digest,
        "compatibility": {
            "architectures": sorted(set(architectures or ["any"])),
            "editions": sorted(set(editions or ["any"])),
            "runtimes": sorted(set(runtimes or [])),
        },
        "all_components_verified": True,
        "publication": {"published": False, "namespace_mutated": False},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component", action="append", required=True, type=Path)
    parser.add_argument("--collection-id", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--summary", default="")
    parser.add_argument("--architecture", action="append")
    parser.add_argument("--edition", action="append")
    parser.add_argument("--runtime", action="append")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        manifests = [load_object(path) for path in args.component]
        result = compose(manifests, args.collection_id, args.name, args.summary,
                         args.architecture, args.edition, args.runtime)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": "eligible", "metapackage_id": result["metapackage_id"],
                          "component_count": len(result["components"]), "published": False}))
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
