#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Resolve a declarative ASCE target in read-only planning mode."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CAPABILITIES = {
    "identity", "messaging", "group-messaging", "attachments", "delivery-receipts",
    "presence", "voice", "video", "sip-registration", "carrier-connectivity",
    "mesh-messaging", "overlay-connectivity", "device-management", "notifications",
    "audit-export",
}
QUALIFICATION_ORDER = [
    "declared", "source-pinned", "built", "installed", "reachable",
    "interoperability-tested", "security-reviewed", "qualified",
]
REQUIRED_POLICY = [
    "authorization_approved", "source_pinned", "license_reviewed",
    "provenance_verified", "security_reviewed", "secrets_externalized",
]


def load_target(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read target JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("target must be a JSON object")
    return data


def validate(target: dict) -> None:
    if target.get("schema_version") != "1.0":
        raise ValueError("schema_version must be 1.0")
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", str(target.get("target_id", ""))):
        raise ValueError("target_id is invalid")
    host = target.get("host")
    if not isinstance(host, dict) or not all(isinstance(host.get(k), str) and host[k] for k in ("os", "release", "architecture", "form", "runtime")):
        raise ValueError("host must declare os, release, architecture, form and runtime")
    providers = target.get("providers")
    if not isinstance(providers, list) or not providers:
        raise ValueError("providers must be a non-empty array")
    seen = set()
    for item in providers:
        if not isinstance(item, dict):
            raise ValueError("provider entries must be objects")
        provider_id = item.get("provider_id")
        if provider_id not in {"belledonne", "olvid", "karrier-one", "carrierone-github", "meshtastic", "zerotier"}:
            raise ValueError(f"unsupported provider_id: {provider_id}")
        if provider_id in seen:
            raise ValueError(f"duplicate provider_id: {provider_id}")
        seen.add(provider_id)
        source = item.get("source")
        if not isinstance(source, dict) or not isinstance(source.get("repository"), str) or not source["repository"].startswith("https://"):
            raise ValueError(f"{provider_id}: source.repository must be HTTPS")
        if not re.fullmatch(r"[a-f0-9]{40,64}", str(source.get("commit", ""))):
            raise ValueError(f"{provider_id}: source.commit must be an immutable full Git SHA")
        if not isinstance(item.get("adapter_id"), str) or not item["adapter_id"]:
            raise ValueError(f"{provider_id}: adapter_id is required")
        if not isinstance(item.get("adapter_version"), str) or not item["adapter_version"]:
            raise ValueError(f"{provider_id}: adapter_version is required")
        declared = item.get("declared_capabilities")
        if not isinstance(declared, list) or not declared or len(set(declared)) != len(declared) or not set(declared) <= CAPABILITIES:
            raise ValueError(f"{provider_id}: declared_capabilities is invalid")
        if item.get("qualification") not in QUALIFICATION_ORDER + ["blocked"]:
            raise ValueError(f"{provider_id}: qualification is invalid")
        if item.get("qualification") == "qualified" and not item.get("evidence_refs"):
            raise ValueError(f"{provider_id}: qualified status requires evidence_refs")
    required = target.get("required_capabilities")
    if not isinstance(required, list) or not required or len(set(required)) != len(required) or not set(required) <= CAPABILITIES:
        raise ValueError("required_capabilities is invalid")
    policy = target.get("policy")
    if not isinstance(policy, dict):
        raise ValueError("policy is required")
    for key in REQUIRED_POLICY + ["bridging_enabled"]:
        if not isinstance(policy.get(key), bool):
            raise ValueError(f"policy.{key} must be boolean")


def resolve(target: dict) -> dict:
    validate(target)
    policy = target["policy"]
    if not all(policy[key] for key in REQUIRED_POLICY):
        status = "blocked"
        reason = "one or more authorization, source, license, provenance, security or secret-handling gates are false"
    else:
        available = set()
        for provider in target["providers"]:
            if provider["qualification"] == "qualified":
                available.update(provider["declared_capabilities"])
        missing = sorted(set(target["required_capabilities"]) - available)
        if missing:
            status = "adapter-required"
            reason = "required capabilities lack independently qualified provider adapters"
        elif policy["bridging_enabled"]:
            status = "partial"
            reason = "bridging is explicitly enabled but cross-provider trust-boundary qualification is not represented by this contract"
        else:
            status = "supported"
            reason = "all required capabilities have qualified provider declarations; target acceptance remains a separate gate"
    return {
        "schema_version": "1.0",
        "target_id": target["target_id"],
        "status": status,
        "reason": reason,
        "required_capabilities": sorted(target["required_capabilities"]),
        "qualified_capabilities": sorted({
            capability for provider in target["providers"]
            if provider["qualification"] == "qualified"
            for capability in provider["declared_capabilities"]
        }),
        "plan_only": True,
        "executable": False,
        "execution_performed": False,
        "network_access_performed": False,
        "credentials_accessed": False,
        "radio_transmission_performed": False,
        "account_or_network_join_performed": False,
        "message_sent": False,
        "bridging_default": "disabled",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        result = resolve(load_target(args.target))
    except ValueError as exc:
        print(f"[bdfs-asce][error] {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
