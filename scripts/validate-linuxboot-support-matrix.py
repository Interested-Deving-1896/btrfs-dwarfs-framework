#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate the BDFS LinuxBoot support matrix, including activation evidence."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas/bdfs/linuxboot-support-matrix.schema.json"

HANDOFF_FIRMWARE = {
    "linuxboot-uefi-dxe": "uefi",
    "linuxboot-coreboot-payload": "coreboot",
    "grub-bios": "legacy-bios",
    "grub-uefi": "uefi",
    "systemd-boot": "uefi",
    "efi-stub": "uefi",
}
LINUXBOOT_TARGET = {
    "linuxboot-uefi-dxe": "uefi-dxe",
    "linuxboot-coreboot-payload": "coreboot-payload",
}


def validate(document: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    errors = [
        f"schema: {error.message}"
        for error in Draft202012Validator(schema).iter_errors(document)
    ]
    firmware = document.get("firmware_artifact", {})
    provenance_uri = firmware.get("provenance_uri", "")
    parsed_provenance = urlsplit(provenance_uri)
    if (
        parsed_provenance.scheme.lower() != "https"
        or not parsed_provenance.netloc
        or any(character.isspace() for character in provenance_uri)
    ):
        errors.append("firmware_artifact.provenance_uri must be an absolute HTTPS URI")

    matrix = document.get("platform_matrix", [])
    linuxboot_rows = []
    for row in matrix:
        state = row.get("status")
        evidence = row.get("evidence", [])
        handoff = row.get("handoff")
        expected_firmware = HANDOFF_FIRMWARE.get(handoff)
        if expected_firmware and row.get("firmware") != expected_firmware:
            errors.append(
                f"{row.get('profile_id')}: {handoff} requires {expected_firmware} firmware"
            )
        if handoff in LINUXBOOT_TARGET:
            linuxboot_rows.append(row)
        if state in {"ci-tested", "emulator-tested", "hardware-tested"} and not evidence:
            errors.append(f"{row.get('profile_id')}: {state} requires evidence")
        if state == "hardware-tested" and not any(
            token.lower().startswith(("board:", "hardware:")) for token in evidence
        ):
            errors.append(
                f"{row.get('profile_id')}: hardware-tested requires board:/hardware: evidence"
            )

    artifact_target = firmware.get("target")
    matching_artifact_rows = [
        row for row in linuxboot_rows
        if LINUXBOOT_TARGET.get(row.get("handoff")) == artifact_target
        and HANDOFF_FIRMWARE.get(row.get("handoff")) == row.get("firmware")
    ]
    if linuxboot_rows and not matching_artifact_rows:
        errors.append(
            "firmware artifact target must be represented by a matching LinuxBoot platform-matrix row"
        )

    if document.get("activation_state") == "verified":
        revision = firmware.get("source_revision", "")
        digest = firmware.get("sha256", "")
        if not re.fullmatch(r"[0-9a-f]{40,64}", revision) or set(revision) == {"0"}:
            errors.append("verified activation requires a non-placeholder immutable firmware source revision")
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or set(digest) == {"0"}:
            errors.append("verified activation requires a non-placeholder firmware SHA-256")
        kernel_manifest = document.get("production_kernel_manifest") or {}
        kernel_revision = kernel_manifest.get("source_revision", "")
        kernel_digest = kernel_manifest.get("sha256", "")
        if kernel_manifest.get("activation_state") != "verified":
            errors.append("verified activation requires a verified BDFS production-kernel manifest")
        if not re.fullmatch(r"[0-9a-f]{40,64}", kernel_revision) or set(kernel_revision) == {"0"}:
            errors.append("verified activation requires a non-placeholder production-kernel manifest revision")
        if not re.fullmatch(r"[0-9a-f]{64}", kernel_digest) or set(kernel_digest) == {"0"}:
            errors.append("verified activation requires a non-placeholder production-kernel manifest SHA-256")
        if not provenance_uri or ".invalid/" in provenance_uri:
            errors.append("verified activation requires a real LinuxBoot firmware provenance URI")
        if "placeholder" in firmware.get("artifact_id", "").lower() or "unpinned" in firmware.get("artifact_id", "").lower():
            errors.append("verified activation cannot use a placeholder LinuxBoot artifact ID")
        tested_linuxboot_rows = [
            row for row in matching_artifact_rows
            if row.get("status") in {"emulator-tested", "hardware-tested"}
            and row.get("evidence")
        ]
        if not tested_linuxboot_rows:
            errors.append(
                "verified activation requires an evidenced emulator/hardware-tested row for the selected LinuxBoot artifact target"
            )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--schema", type=Path, default=SCHEMA)
    args = parser.parse_args()
    try:
        document = json.loads(args.manifest.read_text(encoding="utf-8"))
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"linuxboot-matrix: cannot read JSON: {exc}", file=sys.stderr)
        return 2
    if not isinstance(document, dict) or not isinstance(schema, dict):
        print("linuxboot-matrix: manifest and schema must be JSON objects", file=sys.stderr)
        return 2
    errors = validate(document, schema)
    if errors:
        for error in errors:
            print(f"linuxboot-matrix: {error}", file=sys.stderr)
        return 1
    print(f"LinuxBoot matrix valid: {document.get('manifest_id')} ({document.get('activation_state')})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
