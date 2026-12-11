#!/usr/bin/env python3
"""Read-only planner for BDFS Agnostic Sovereign eSIM targets."""
import argparse
import json
import re
import sys
from pathlib import Path

SHA1 = re.compile(r"^[0-9a-f]{40}$")
HTTPS = re.compile(r"^https://")
SECRET_VALUE_HINTS = ("activation_code", "matching_id", "iccid", "imsi", "eid", "private_key", "password", "token")


def plan(target):
    errors = []
    adapters = target.get("adapters", [])
    seen = set()
    covered = set()
    qualified = set()
    for adapter in adapters:
        aid = adapter.get("id", "")
        if aid in seen:
            errors.append(f"duplicate adapter id: {aid}")
        seen.add(aid)
        if not SHA1.fullmatch(adapter.get("revision", "")) or set(adapter.get("revision", "")) == {"0"}:
            errors.append(f"{aid}: revision must be a non-placeholder full 40-character commit SHA")
        if not HTTPS.match(adapter.get("source", "")):
            errors.append(f"{aid}: source must use HTTPS")
        if adapter.get("qualification") in ("operator-authorized", "qualified") and not adapter.get("evidence"):
            errors.append(f"{aid}: authorization/qualification requires evidence")
        covered.update(adapter.get("capabilities", []))
        if adapter.get("qualification") == "qualified":
            qualified.update(adapter.get("capabilities", []))
        for ref in adapter.get("secret_refs", []):
            if not isinstance(ref, str) or not ref or "://" not in ref and not ref.startswith(("env:", "file:", "vault:", "kms:")):
                errors.append(f"{aid}: secret reference must identify an external secret provider")
    policy = target.get("policy", {})
    required_policy = ("source_admission", "operator_authorization", "device_authorization",
                       "profile_mutation", "purchase_or_activation", "radio_or_network_attachment",
                       "secret_reference_provider_configured")
    blocked = [key for key in required_policy if policy.get(key) is not True]
    required = set(target.get("required_capabilities", []))
    missing = sorted(required - qualified)
    declared_only = sorted(required & covered - qualified)
    if errors:
        status = "invalid"
    elif blocked:
        status = "blocked"
    elif missing:
        status = "adapter-required"
    else:
        status = "supported"
    return {
        "target": target.get("target"),
        "status": status,
        "required_capabilities": sorted(required),
        "qualified_capabilities": sorted(qualified),
        "missing_qualified_capabilities": missing,
        "declared_but_unqualified_capabilities": declared_only,
        "blocked_policy_gates": blocked,
        "errors": errors,
        "plan_only": True,
        "executable": False,
        "execution_performed": False,
        "network_access_performed": False,
        "credentials_accessed": False,
        "profile_download_or_mutation_performed": False,
        "purchase_or_activation_performed": False,
        "radio_or_network_attachment_performed": False
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path)
    args = parser.parse_args()
    try:
        target = json.loads(args.target.read_text(encoding="utf-8"))
        result = plan(target)
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "invalid", "errors": [str(exc)], "plan_only": True, "executable": False}, indent=2))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 1 if result["status"] == "invalid" else 0


if __name__ == "__main__":
    sys.exit(main())
