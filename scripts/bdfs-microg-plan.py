#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Create a deterministic, read-only BDFS plan for pinned MicroG components."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

COMPONENTS = {
    "gmscore": "https://github.com/microg/GmsCore",
    "unifiednlp": "https://github.com/microg/UnifiedNlp",
    "gsfproxy": "https://github.com/microg/GsfProxy",
    "ichnaea-nlp-backend": "https://github.com/microg/IchnaeaNlpBackend",
    "applewifi-nlp-backend": "https://github.com/microg/AppleWifiNlpBackend",
    "nominatim-geocoder-backend": "https://github.com/microg/NominatimGeocoderBackend",
    "openwlanmap-nlp-backend": "https://github.com/microg/OpenWlanMapNlpBackend",
}
API_LEVELS = range(1, 1000)
LINEAGES = {"aosp", "lineageos", "grapheneos", "calyxos", "other", "unknown"}
ABIS = {"arm64-v8a", "armeabi-v7a", "x86_64", "x86", "unknown"}
SIGNING_MODELS = {"platform-signed", "signature-spoofing", "privileged-extension", "user-installed", "unknown"}
SHA1 = re.compile(r"^[a-f0-9]{40}$")
TARGET_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read manifest: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("manifest must be a JSON object")
    required = {"schema_version", "target_id", "android_api_level", "rom_lineage", "abi", "signing_model", "components"}
    if set(data) != required:
        raise ValueError(f"manifest keys must be exactly: {', '.join(sorted(required))}")
    if data["schema_version"] != "1.0":
        raise ValueError("unsupported schema_version")
    if not isinstance(data["target_id"], str) or not TARGET_ID.fullmatch(data["target_id"]):
        raise ValueError("invalid target_id")
    api = data["android_api_level"]
    if isinstance(api, bool) or not isinstance(api, int) or api not in API_LEVELS:
        raise ValueError("android_api_level must be a positive integer")
    if not isinstance(data["rom_lineage"], str) or data["rom_lineage"] not in LINEAGES:
        raise ValueError("unsupported rom_lineage")
    if not isinstance(data["abi"], str) or data["abi"] not in ABIS:
        raise ValueError("unsupported abi")
    if not isinstance(data["signing_model"], str) or data["signing_model"] not in SIGNING_MODELS:
        raise ValueError("unsupported signing_model")
    components = data["components"]
    if not isinstance(components, list):
        raise ValueError("components must be an array")
    seen: set[str] = set()
    gmscore_selected = False
    for item in components:
        if not isinstance(item, dict) or set(item) != {"id", "repository", "revision", "selected"}:
            raise ValueError("each component must contain exactly id, repository, revision, selected")
        component_id = item["id"]
        if not isinstance(component_id, str) or component_id not in COMPONENTS:
            raise ValueError(f"unsupported component: {component_id!r}")
        if component_id in seen:
            raise ValueError(f"duplicate component: {component_id}")
        seen.add(component_id)
        if not isinstance(item["repository"], str) or item["repository"] != COMPONENTS[component_id]:
            raise ValueError(f"repository mismatch for {component_id}")
        if not isinstance(item["revision"], str) or not SHA1.fullmatch(item["revision"]):
            raise ValueError(f"{component_id} must be pinned to a full lowercase 40-character commit SHA")
        if not isinstance(item["selected"], bool):
            raise ValueError(f"{component_id}.selected must be boolean")
        if component_id == "gmscore" and item["selected"]:
            gmscore_selected = True
    if not gmscore_selected:
        raise ValueError("gmscore must be present and selected")
    return data


def make_plan(manifest: dict[str, Any]) -> dict[str, Any]:
    selected = []
    excluded = []
    for item in sorted(manifest["components"], key=lambda entry: entry["id"]):
        row = {
            "id": item["id"],
            "repository": item["repository"],
            "revision": item["revision"],
            "state": "selected-review-required" if item["selected"] else "not-selected",
            "qualification": "unverified",
        }
        (selected if item["selected"] else excluded).append(row)
    review = []
    if manifest["signing_model"] in {"platform-signed", "signature-spoofing", "privileged-extension", "unknown"}:
        review.append("ROM signing and privileged-permission integration requires platform-owner review")
    if manifest["rom_lineage"] == "unknown" or manifest["abi"] == "unknown":
        review.append("target lineage or ABI is unknown; compatibility cannot be qualified")
    if any(row["id"].endswith("backend") for row in selected):
        review.append("selected location backend requires service, privacy, network, and license review")
    namespace = {
        "schema_version": "1.0",
        "namespace_id": "microg-" + manifest["target_id"],
        "target_id": manifest["target_id"],
        "mount_model": "bdfs-blend",
        "namespace_root": "var/lib/bdfs/namespaces/microg/" + manifest["target_id"],
        "layers": [
            {
                "role": "upper",
                "backend": "btrfs",
                "access": "read-write",
                "purpose": "target-local metadata, explicit overrides, and promoted writable state",
            },
            {
                "role": "lower",
                "backend": "dwarfs",
                "access": "read-only",
                "purpose": "verified immutable MicroG artifact sets only",
            },
        ],
        "entries": [
            {"path": "manifest.json", "kind": "target-manifest", "state": "declared"},
            {"path": "plan.json", "kind": "component-plan", "state": "generated"},
            {"path": "artifacts/", "kind": "artifact-directory", "state": "empty-until-verified"},
            {"path": "evidence/", "kind": "evidence-directory", "state": "empty-until-verified"},
        ],
        "policy": {
            "plan_only": True,
            "allow_unverified_artifacts_in_lower": False,
            "allow_safetynet_fix": False,
        },
    }
    payload = {
        "schema_version": "1.0",
        "plan_id": "bdfs-microg-" + hashlib.sha256(
            json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:16],
        "target_id": manifest["target_id"],
        "namespace": namespace,
        "target": {
            "android_api_level": manifest["android_api_level"],
            "rom_lineage": manifest["rom_lineage"],
            "abi": manifest["abi"],
            "signing_model": manifest["signing_model"],
        },
        "selected_components": selected,
        "not_selected_components": excluded,
        "review_required": review,
        "qualification": "unverified",
        "plan_only": True,
        "executable": False,
        "execution_performed": False,
    }
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="write JSON to this path; stdout when omitted")
    args = parser.parse_args(argv)
    try:
        result = json.dumps(make_plan(load_manifest(args.manifest)), indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(result, encoding="utf-8")
        else:
            sys.stdout.write(result)
    except (OSError, ValueError) as exc:
        print(f"bdfs-microg-plan: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
