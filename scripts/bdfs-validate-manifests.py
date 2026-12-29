#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate BDFS FHE/DTE and platform capability profiles."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:
    raise SystemExit("jsonschema is required: python3 -m pip install jsonschema") from exc

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = {
    "filesystem": ROOT / "schemas/bdfs/filesystem-hierarchy-profile.schema.json",
    "distribution": ROOT / "schemas/bdfs/linux-distribution-profile.schema.json",
    "kernel": ROOT / "schemas/bdfs/linux-kernel-profile.schema.json",
    "tree": ROOT / "schemas/bdfs/directory-tree-manifest.schema.json",
    "xnulinux": ROOT / "schemas/xnulinux-platform-capability.schema.json",
    "architecture-hardware": ROOT / "schemas/bdfs/architecture-hardware-profile.schema.json",
    "architecture-hardware-provider-result": ROOT / "schemas/bdfs/architecture-hardware-provider-result.schema.json",
}


def validate_aahe_evidence(document: dict, document_path: Path) -> list[str]:
    """Enforce unique evidence IDs and resolve every AAHE evidence reference."""
    failures: list[str] = []
    evidence = document.get("evidence", [])
    evidence_ids = [item.get("id") for item in evidence if isinstance(item, dict)]
    known = set(evidence_ids)
    if len(evidence_ids) != len(known):
        failures.append(f"{document_path}:evidence: duplicate evidence IDs are not allowed")

    def check_timestamp(value: object, location: str) -> None:
        if not isinstance(value, str):
            return
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError("timezone offset is required")
        except (TypeError, ValueError) as exc:
            failures.append(
                f"{document_path}:{location}: invalid RFC 3339 date-time: {exc}"
            )

    host = document.get("host", {})
    if isinstance(host, dict):
        check_timestamp(host.get("observed_at"), "host/observed_at")
    for index, item in enumerate(evidence):
        if isinstance(item, dict):
            check_timestamp(item.get("observed_at"), f"evidence/{index}/observed_at")

    def check_refs(refs: object, location: str) -> None:
        if not isinstance(refs, list):
            return
        for ref in refs:
            if ref not in known:
                failures.append(
                    f"{document_path}:{location}: evidence reference {ref!r} does not resolve"
                )

    evidence_by_id = {
        item.get("id"): item for item in evidence
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    required_kinds = {
        "cross-build-validated": {"cross-compiled"},
        "native-runtime-tested": {"native-hardware"},
        "driver-validated": {"native-hardware"},
        "workload-validated": {"native-hardware"},
        "verified-supported": {"native-hardware"},
    }

    def check_claimed_state(state: object, refs: object, location: str) -> None:
        """Prevent high-confidence claims without matching successful evidence."""
        if state not in required_kinds:
            return
        if not isinstance(refs, list) or not refs:
            failures.append(
                f"{document_path}:{location}: state {state!r} requires evidence references"
            )
            return
        candidates = [
            evidence_by_id[ref] for ref in refs
            if ref in evidence_by_id
        ]
        required = required_kinds[state]
        if not any(item.get("kind") in required and item.get("result") == "pass"
                   for item in candidates):
            failures.append(
                f"{document_path}:{location}: state {state!r} requires passing "
                f"evidence of kind {sorted(required)!r}"
            )
            return
        matching = [
            item for item in candidates
            if item.get("kind") in required and item.get("result") == "pass"
        ]
        if state == "verified-supported" and not any(
            item.get("host_fingerprint") for item in matching
        ):
            failures.append(
                f"{document_path}:{location}: verified-supported requires a "
                "passing native-hardware evidence item with host_fingerprint"
            )
        if state == "driver-validated" and not any(
            item.get("driver") for item in matching
        ):
            failures.append(
                f"{document_path}:{location}: driver-validated requires the "
                "validated driver version in its passing native-hardware evidence"
            )
        if state == "workload-validated" and not any(
            item.get("device_fingerprint") and item.get("runtime")
            for item in matching
        ):
            failures.append(
                f"{document_path}:{location}: workload-validated requires "
                "device_fingerprint and runtime in passing native-hardware evidence"
            )

    for section in ("cpu", "gpu", "npu", "tpu"):
        engine = document.get(section, {})
        if not isinstance(engine, dict):
            continue
        check_refs(engine.get("evidence_refs", []), f"{section}/evidence_refs")
        check_claimed_state(
            engine.get("state"), engine.get("evidence_refs", []), f"{section}/state"
        )
        for index, capability in enumerate(engine.get("capabilities", [])):
            if isinstance(capability, dict):
                check_refs(
                    capability.get("evidence_refs", []),
                    f"{section}/capabilities/{index}/evidence_refs",
                )
                check_claimed_state(
                    capability.get("state"), capability.get("evidence_refs", []),
                    f"{section}/capabilities/{index}/state",
                )
        for index, device in enumerate(engine.get("devices", [])):
            if isinstance(device, dict):
                check_refs(device.get("evidence_refs", []), f"{section}/devices/{index}/evidence_refs")
    provider_ids: set[str] = set()
    for index, provider in enumerate(document.get("provider_adapters", [])):
        if not isinstance(provider, dict):
            continue
        provider_id = provider.get("provider_id")
        if provider_id in provider_ids:
            failures.append(
                f"{document_path}:provider_adapters/{index}/provider_id: duplicate provider ID {provider_id!r}"
            )
        provider_ids.add(provider_id)
        if provider.get("access") != "read-only":
            failures.append(
                f"{document_path}:provider_adapters/{index}/access: providers must be declared read-only"
            )
        check_refs(
            provider.get("evidence_refs", []),
            f"provider_adapters/{index}/evidence_refs",
        )

    qualification = document.get("bdfs_qualification", {})
    if isinstance(qualification, dict):
        for name, item in qualification.items():
            if isinstance(item, dict):
                refs = item.get("evidence_refs", [])
                check_refs(refs, f"bdfs_qualification/{name}/evidence_refs")
                check_claimed_state(
                    item.get("state"), refs, f"bdfs_qualification/{name}/state"
                )
    return failures


def validate_document(document_path: Path, kind: str) -> list[str]:
    schema_path = SCHEMAS[kind]
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        document = json.loads(document_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{document_path}: cannot read JSON: {exc}"]
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    failures = [
        f"{document_path}:{'/'.join(str(part) for part in error.absolute_path) or '<root>'}: {error.message}"
        for error in sorted(validator.iter_errors(document), key=lambda item: list(map(str, item.absolute_path)))
    ]
    if kind == "xnulinux" and not failures:
        observed_at = document.get("qualification", {}).get("observed_at", "")
        try:
            parsed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError("timezone offset is required")
        except (AttributeError, TypeError, ValueError) as exc:
            failures.append(f"{document_path}:qualification/observed_at: invalid RFC 3339 date-time: {exc}")
    if kind == "architecture-hardware" and not failures:
        failures.extend(validate_aahe_evidence(document, document_path))
    if kind == "architecture-hardware-provider-result" and not failures:
        collected_at = document.get("collected_at", "")
        try:
            parsed = datetime.fromisoformat(collected_at.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError("timezone offset is required")
        except (AttributeError, TypeError, ValueError) as exc:
            failures.append(
                f"{document_path}:collected_at: invalid RFC 3339 date-time: {exc}"
            )
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--profiles-root",
        type=Path,
        help="validate JSON profiles under filesystem/, distribution/, kernel/, xnulinux/ and architecture-hardware/",
    )
    parser.add_argument("--schema-kind", choices=sorted(SCHEMAS), help="schema kind for one manifest/document")
    parser.add_argument("--document", type=Path, help="one JSON document to validate")
    args = parser.parse_args(argv)
    if args.document and not args.schema_kind:
        parser.error("--document requires --schema-kind")
    if not args.document and not args.profiles_root:
        parser.error("provide --profiles-root or --document")

    failures: list[str] = []
    checked = 0
    if args.profiles_root:
        for folder, kind in (
            ("filesystem", "filesystem"),
            ("distribution", "distribution"),
            ("kernel", "kernel"),
            ("xnulinux", "xnulinux"),
            ("architecture-hardware", "architecture-hardware"),
        ):
            directory = args.profiles_root / folder
            if not directory.exists():
                continue
            for document in sorted(directory.glob("*.json")):
                checked += 1
                failures.extend(validate_document(document, kind))
    if args.document:
        checked += 1
        failures.extend(validate_document(args.document, args.schema_kind))

    if failures:
        for failure in failures:
            print(f"[bdfs-manifest][error] {failure}", file=sys.stderr)
        return 1
    print(f"BDFS manifest validation passed ({checked} document(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
