#!/usr/bin/env python3
"""Validate and print a read-only BDFS ASCE plan; never contact providers."""
import argparse
import json
import re
import sys
from pathlib import Path

PLACEHOLDER = re.compile(r"^(REPLACE_|TODO$|UNKNOWN$)", re.IGNORECASE)


def build_plan(target):
    adapters = target["adapters"]
    ids = [item["id"] for item in adapters]
    if len(ids) != len(set(ids)):
        raise ValueError("adapter ids must be unique")
    for item in adapters:
        if PLACEHOLDER.match(item["revision"]):
            raise ValueError(f"{item['id']}: revision must be an immutable commit")
        if item["secret_ref"] is not None and not re.match(
            r"^(vault|keyring|secret-manager)://\S+$", item["secret_ref"]
        ):
            raise ValueError(f"{item['id']}: secret_ref must be an external reference")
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
