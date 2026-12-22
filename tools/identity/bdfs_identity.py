#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only BDFS identity registry validator and Linux account observation planner.

This tool never writes account databases or registry files. Linux observations are
read only from explicitly supplied passwd/group fixture or export files; it does
not default to /etc/passwd or /etc/group and does not contact Incus.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:
    raise SystemExit("jsonschema is required: python3 -m pip install -r tools/identity/requirements.txt") from exc

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_SCHEMA = ROOT / "schemas/bdfs/identity-registry.schema.json"


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: cannot read JSON: {exc}") from exc


def validate_registry(document: dict) -> list[str]:
    schema = load_json(REGISTRY_SCHEMA)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [
        f"{'/'.join(str(part) for part in error.absolute_path) or '<root>'}: {error.message}"
        for error in sorted(validator.iter_errors(document), key=lambda item: list(map(str, item.absolute_path)))
    ]


def parse_linux_accounts(passwd_path: Path, group_path: Path, target_id: str) -> dict:
    """Parse explicitly supplied passwd/group data; never resolves live NSS."""
    groups_by_gid: dict[int, set[str]] = defaultdict(set)
    try:
        group_lines = group_path.read_text(encoding="utf-8").splitlines()
        passwd_lines = passwd_path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ValueError(f"cannot read account input: {exc}") from exc

    for number, line in enumerate(group_lines, 1):
        if not line or line.startswith("#"):
            continue
        fields = line.split(":")
        if len(fields) != 4:
            raise ValueError(f"{group_path}:{number}: expected 4 colon-separated fields")
        name, _password, gid_text, members = fields
        try:
            gid = int(gid_text, 10)
        except ValueError as exc:
            raise ValueError(f"{group_path}:{number}: invalid numeric GID") from exc
        groups_by_gid[gid].add(name)
        for member in filter(None, members.split(",")):
            groups_by_gid[("member", member)].add(name)  # type: ignore[index]

    accounts = []
    seen_names: set[str] = set()
    for number, line in enumerate(passwd_lines, 1):
        if not line or line.startswith("#"):
            continue
        fields = line.split(":")
        if len(fields) != 7:
            raise ValueError(f"{passwd_path}:{number}: expected 7 colon-separated fields")
        name, _password, uid_text, gid_text, _gecos, home, _shell = fields
        if not name or name in seen_names:
            raise ValueError(f"{passwd_path}:{number}: empty or duplicate account name")
        seen_names.add(name)
        try:
            uid, gid = int(uid_text, 10), int(gid_text, 10)
        except ValueError as exc:
            raise ValueError(f"{passwd_path}:{number}: invalid numeric UID/GID") from exc
        group_names = set(groups_by_gid.get(gid, set()))
        group_names.update(groups_by_gid.get(("member", name), set()))  # type: ignore[arg-type]
        accounts.append({
            "targetId": target_id,
            "platform": "linux",
            "nativeAccountId": name,
            "uid": uid,
            "gid": gid,
            "homePath": home,
            "supplementaryGroups": sorted(group_names),
        })
    return {"schemaVersion": "1.0.0", "targetId": target_id, "accounts": accounts}


def build_plan(registry: dict, observation: dict) -> dict:
    """Compare an offline observation to explicit mappings; never infer identity."""
    errors = validate_registry(registry)
    if errors:
        raise ValueError("invalid registry: " + "; ".join(errors))
    if observation.get("schemaVersion") != "1.0.0" or not observation.get("targetId"):
        raise ValueError("observation requires schemaVersion 1.0.0 and targetId")
    if not isinstance(observation.get("accounts"), list):
        raise ValueError("observation accounts must be a list")

    target_id = observation["targetId"]
    mappings = []
    for principal in registry["principals"]:
        for mapping in principal["mappings"]:
            if mapping["targetId"] == target_id:
                mappings.append((principal, mapping))

    duplicate_mapping_keys = Counter(m["nativeAccountId"] for _, m in mappings)
    duplicate_uids = Counter(a.get("uid") for a in observation["accounts"] if isinstance(a, dict))
    results = []
    mapped_observed = set()
    for account in observation["accounts"]:
        if not isinstance(account, dict) or account.get("targetId") != target_id:
            raise ValueError("every account must be an object scoped to the observation targetId")
        matches = [(p, m) for p, m in mappings if m["nativeAccountId"] == account.get("nativeAccountId")]
        if duplicate_uids[account.get("uid")] > 1:
            status = "collision"
            principal_id = matches[0][0]["principalId"] if len(matches) == 1 else None
            reason = "multiple observed accounts share this UID"
            if len(matches) == 1:
                mapped_observed.add((principal_id, matches[0][1]["nativeAccountId"]))
        elif len(matches) > 1 or duplicate_mapping_keys[account.get("nativeAccountId")] > 1:
            status = "ambiguous"
            principal_id = None
            reason = "multiple principals claim this target-local account name"
        elif not matches:
            status = "unmapped"
            principal_id = None
            reason = "no explicit principal mapping; identity is not inferred"
        else:
            principal, mapping = matches[0]
            principal_id = principal["principalId"]
            mapped_observed.add((principal_id, mapping["nativeAccountId"]))
            drift = any(
                key in mapping and mapping[key] != account.get(key)
                for key in ("uid", "gid", "homePath")
            )
            if drift:
                status, reason = "drifted", "one or more mapped native attributes differ"
            else:
                status, reason = "matched", "explicit target-local mapping matches observation"
        results.append({
            "nativeAccountId": account["nativeAccountId"],
            "uid": account.get("uid"),
            "gid": account.get("gid"),
            "principalId": principal_id,
            "status": status,
            "reason": reason,
        })

    missing = []
    for principal, mapping in mappings:
        if (principal["principalId"], mapping["nativeAccountId"]) not in mapped_observed:
            missing.append({
                "principalId": principal["principalId"],
                "nativeAccountId": mapping["nativeAccountId"],
                "status": "missing",
                "reason": "registry mapping has no corresponding observed account",
            })
    return {
        "schemaVersion": "1.0.0",
        "mode": "read-only-plan",
        "authorityId": registry["authorityId"],
        "registryRevision": registry["revision"],
        "targetId": target_id,
        "accountResults": results,
        "missingMappings": missing,
        "writesPerformed": False,
        "identityInference": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="validate a registry JSON file")
    validate.add_argument("--registry", required=True, type=Path)
    observe = sub.add_parser("observe-linux", help="parse explicit offline passwd/group inputs")
    observe.add_argument("--passwd-file", required=True, type=Path)
    observe.add_argument("--group-file", required=True, type=Path)
    observe.add_argument("--target-id", required=True)
    plan = sub.add_parser("plan", help="compare a registry with an observation JSON file")
    plan.add_argument("--registry", required=True, type=Path)
    plan.add_argument("--observation", required=True, type=Path)
    args = parser.parse_args(argv)

    try:
        if args.command == "validate":
            registry = load_json(args.registry)
            failures = validate_registry(registry)
            if failures:
                for failure in failures:
                    print(f"[bdfs-identity][error] {failure}", file=sys.stderr)
                return 1
            print(json.dumps({"valid": True, "principalCount": len(registry["principals"])}, indent=2))
        elif args.command == "observe-linux":
            print(json.dumps(parse_linux_accounts(args.passwd_file, args.group_file, args.target_id), indent=2))
        else:
            registry = load_json(args.registry)
            observation = load_json(args.observation)
            print(json.dumps(build_plan(registry, observation), indent=2))
    except (ValueError, KeyError, TypeError) as exc:
        print(f"[bdfs-identity][error] {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
