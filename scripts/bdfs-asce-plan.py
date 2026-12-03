#!/usr/bin/env python3
"""Validate and print a read-only BDFS ASCE plan; never contact providers."""
import argparse
import json
import re
import sys
from pathlib import Path

PLACEHOLDER = re.compile(r"^(REPLACE_|TODO$|UNKNOWN$)", re.IGNORECASE)
IMMUTABLE_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$", re.IGNORECASE)
POLICY_OPERATIONS = {
    "allow_network": "network",
    "allow_authentication": "authentication",
    "allow_read": "read",
    "allow_write": "write",
    "allow_delete": "delete",
    "allow_share": "share",
    "allow_federation": "federation",
    "allow_pin": "pin",
    "allow_unpin": "unpin",
    "allow_replication": "replication",
    "allow_migration": "migration",
    "allow_deployment": "deployment",
}


def build_plan(target):
    adapters = target["adapters"]
    ids = [item["id"] for item in adapters]
    if len(ids) != len(set(ids)):
        raise ValueError("adapter ids must be unique")
    for item in adapters:
        revision = item["revision"]
        if PLACEHOLDER.match(revision) or not IMMUTABLE_REVISION.fullmatch(revision):
            raise ValueError(f"{item['id']}: revision must be an immutable 40- or 64-character Git commit")
        secret_ref = item["secret_ref"]
        if secret_ref is not None and not re.match(
            r"^(vault|keyring|secret-manager)://\S+$", secret_ref
        ):
            raise ValueError(f"{item['id']}: secret_ref must be an external reference")
    policy = target["policy"]
    operation_gates = {
        operation: {
            "requested_by_policy": policy[key],
            "execution_available": False,
            "status": (
                "blocked-execution-not-implemented"
                if policy[key]
                else "disabled-by-policy"
            ),
        }
        for key, operation in POLICY_OPERATIONS.items()
    }
    return {
        "engine": target["engine"],
        "target": target["target"]["name"],
        "adapter_count": len(adapters),
        "adapters": [
            {
                "id": item["id"],
                "kind": item["kind"],
                "source": item["source"],
                "revision": item["revision"],
                "declared_capabilities": sorted(item["capabilities"]),
                "qualification": item["qualification"],
                "qualified": item["qualification"] == "qualified",
            }
            for item in adapters
        ],
        "policy_requested": dict(sorted(policy.items())),
        "operation_gates": operation_gates,
        "plan_only": True,
        "executable": False,
        "execution_performed": False,
        "network_access_performed": False,
        "authentication_performed": False,
        "data_read_or_written": False,
        "sharing_or_federation_performed": False,
        "pinning_or_replication_performed": False,
        "migration_or_deployment_performed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path)
    args = parser.parse_args()
    try:
        target = json.loads(args.target.read_text(encoding="utf-8"))
        plan = build_plan(target)
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"ASCE plan rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(plan, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
