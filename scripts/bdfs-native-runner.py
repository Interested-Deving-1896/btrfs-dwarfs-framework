#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only BDFS Native Runner integration discovery and self-transfer planner.

This tool classifies integrations and emits offline export/import plans. It
never executes adapters, copies payloads, mounts filesystems, or changes a host.
"""
from __future__ import annotations

import argparse
import configparser
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from typing import Any

ENGINE_ID = "bdfs-native-runner"
REPOSITORY = "https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework"
IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9._-]{1,95}$")


def load_submodules(root: Path) -> dict[str, str]:
    """Read .gitmodules metadata without invoking Git or fetching remotes."""
    config = configparser.ConfigParser(interpolation=None)
    path = root / ".gitmodules"
    if not path.is_file():
        return {}
    try:
        config.read(path, encoding="utf-8")
    except (OSError, configparser.Error) as exc:
        raise ValueError(f"cannot parse .gitmodules: {exc}") from exc
    result: dict[str, str] = {}
    for section in config.sections():
        if not section.startswith('submodule "'):
            continue
        entry_path = config.get(section, "path", fallback="").strip()
        url = config.get(section, "url", fallback="").strip()
        if not entry_path or entry_path.startswith("/") or ".." in Path(entry_path).parts:
            raise ValueError(f"unsafe submodule path in {section}")
        if not entry_path.startswith("integrations/"):
            continue
        # Never copy URL userinfo, query strings, or fragments into inventory evidence.
        if url:
            parsed = urlsplit(url)
            if parsed.scheme and parsed.netloc:
                host = parsed.hostname or ""
                if parsed.port:
                    host = host + ":" + str(parsed.port)
                url = urlunsplit((parsed.scheme, host, parsed.path, "", ""))
            elif "@" in url and ":" in url:
                url = url.split("@", 1)[1]
        result[entry_path.removeprefix("integrations/")] = url
    return result


def _adapter_manifest(entry: Path) -> tuple[dict[str, Any] | None, str | None]:
    path = entry / "bdfs-integration.json"
    if not path.is_file():
        return None, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: invalid JSON: {exc}") from exc
    return data, path.relative_to(entry.parent.parent).as_posix()


def discover(root: Path, inventory_id: str) -> dict[str, Any]:
    root = root.resolve(strict=True)
    integrations = root / "integrations"
    if not integrations.is_dir():
        raise ValueError(f"missing integrations directory: {integrations}")
    submodules = load_submodules(root)
    entries: list[dict[str, Any]] = []
    for item in sorted(integrations.iterdir(), key=lambda p: p.name):
        if item.is_symlink():
            kind = "unknown"
            qualification = "manifest-required"
            operations = {"inspect": "unsupported", "export": "unsupported",
                          "import": "unsupported", "execute": "disabled"}
            source = {"type": "unknown"}
            notes = ["symlink entry is recorded but never followed"]
            manifest_path = None
            entrypoint = None
        elif item.name in submodules:
            kind = "upstream-submodule"
            qualification = "not-applicable"
            operations = {"inspect": "unverified", "export": "unsupported",
                          "import": "unsupported", "execute": "disabled"}
            source = {"type": "git-submodule"}
            if submodules[item.name]:
                source["url"] = submodules[item.name]
            notes = ["source checkout is not a BDFS adapter; no submodule is fetched or executed"]
            manifest_path = None
            entrypoint = None
        elif item.is_dir():
            manifest, manifest_path = _adapter_manifest(item)
            if manifest is not None:
                required = {"schema_version", "integration_id", "entrypoint",
                            "declared_operations", "execution_policy", "qualification"}
                if not required.issubset(manifest):
                    raise ValueError(f"{item / 'bdfs-integration.json'}: missing required fields")
                if manifest["schema_version"] != "1.0" or manifest["execution_policy"] != "disabled":
                    raise ValueError(f"{item / 'bdfs-integration.json'}: unsupported schema or unsafe execution policy")
                if not IDENTIFIER.fullmatch(manifest["integration_id"]):
                    raise ValueError(f"{item / 'bdfs-integration.json'}: invalid integration_id")
                entrypoint = str(manifest["entrypoint"])
                if Path(entrypoint).is_absolute() or ".." in Path(entrypoint).parts:
                    raise ValueError(f"{item / 'bdfs-integration.json'}: unsafe entrypoint")
                candidate = item / entrypoint
                try:
                    resolved_entrypoint = candidate.resolve(strict=True)
                    resolved_entrypoint.relative_to(item.resolve(strict=True))
                except (OSError, ValueError) as exc:
                    raise ValueError(f"{item / 'bdfs-integration.json'}: entrypoint escapes adapter or is missing") from exc
                if candidate.is_symlink() or not resolved_entrypoint.is_file():
                    raise ValueError(f"{item / 'bdfs-integration.json'}: entrypoint must be a regular in-directory file")
                kind = "native-adapter"
                qualification = "unverified"
                declared = set(manifest["declared_operations"])
                operations = {
                    "inspect": "unverified" if "status" in declared or "inspect" in declared else "unsupported",
                    "export": "unverified" if "export" in declared else "unsupported",
                    "import": "unverified" if "import" in declared else "unsupported",
                    "execute": "disabled",
                }
                source = {"type": "local"}
                notes = ["manifest records documented intent only; adapter execution and round-trip qualification are disabled"]
            else:
                has_code = any(child.is_file() for child in item.iterdir())
                kind = "integration-tool" if has_code else "unknown"
                qualification = "manifest-required"
                operations = {"inspect": "unverified", "export": "unsupported",
                              "import": "unsupported", "execute": "disabled"}
                source = {"type": "local"}
                notes = ["add a reviewed bdfs-integration.json before this entry can be admitted to a transfer plan"]
                entrypoint = None
        else:
            kind = "unknown"
            qualification = "manifest-required"
            operations = {"inspect": "unsupported", "export": "unsupported",
                          "import": "unsupported", "execute": "disabled"}
            source = {"type": "unknown"}
            notes = ["non-directory entry is not an adapter"]
            manifest_path = None
            entrypoint = None
        record: dict[str, Any] = {
            "entry_id": item.name.lower().replace("_", "-"),
            "path": item.name,
            "kind": kind,
            "qualification": qualification,
            "operations": operations,
            "source": source,
            "notes": notes,
        }
        if manifest_path:
            record["manifest_path"] = manifest_path
        if entrypoint:
            record["entrypoint"] = entrypoint
        entries.append(record)
    return {
        "schema_version": "1.0",
        "inventory_id": inventory_id,
        "source_root": "integrations",
        "entries": entries,
    }


def plan_transfer(operation: str, inventory: dict[str, Any], revision: str,
                  plan_id: str) -> dict[str, Any]:
    if not re.fullmatch(r"[a-f0-9]{40,64}", revision):
        raise ValueError("source revision must be a full 40- or 64-character hexadecimal object ID")
    blocked = [
        entry["entry_id"] for entry in inventory["entries"]
        if entry["qualification"] in {"unverified", "manifest-required"}
        or entry["kind"] == "upstream-submodule"
    ]
    actions = [
        "pin the runner source to the supplied immutable revision",
        "include the versioned integration inventory and adapter manifests as metadata",
        "preserve upstream submodule identity as references; do not recursively vendor submodule content",
        "reject entries without a reviewed manifest or independent capability qualification",
        "verify artifact digests and provenance before any separately authorized materialization",
        "keep imported content inert; do not execute adapter entrypoints or hooks",
    ]
    if operation == "self-import":
        actions.insert(0, "validate the incoming runner manifest and compare its inventory with the local discovery snapshot")
        actions.append("produce a staging recommendation only; no files are copied or activated")
    else:
        actions.insert(0, "describe a reproducible source bundle containing the runner and eligible integration metadata")
        actions.append("produce an export recommendation only; no archive or payload is created")
    return {
        "schema_version": "1.0",
        "plan_id": plan_id,
        "operation": operation,
        "mode": "plan-only",
        "runner": {
            "engine_id": ENGINE_ID,
            "source_repository": REPOSITORY,
            "source_revision": revision,
        },
        "inventory_id": inventory["inventory_id"],
        "integration_count": len(inventory["entries"]),
        "blocked_entries": blocked,
        "actions": actions,
        "safety": {
            "writes_performed": False,
            "mounts_performed": False,
            "commands_executed": False,
            "publication_performed": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("discover", help="classify integrations without executing them")
    scan.add_argument("--root", type=Path, default=Path.cwd())
    scan.add_argument("--inventory-id", default="bdfs-integrations-main")
    scan.add_argument("--output", type=Path)
    for name in ("plan-export", "plan-import"):
        cmd = sub.add_parser(name, help=f"emit an offline self-{name[5:]} plan")
        cmd.add_argument("--inventory", required=True, type=Path)
        cmd.add_argument("--revision", required=True)
        cmd.add_argument("--plan-id", default=f"bdfs-native-runner-{name[5:]}")
        cmd.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "discover":
            result = discover(args.root, args.inventory_id)
        else:
            inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
            if inventory.get("schema_version") != "1.0" or inventory.get("source_root") != "integrations":
                raise ValueError("unsupported integration inventory")
            result = plan_transfer("self-export" if args.command == "plan-export" else "self-import",
                                   inventory, args.revision, args.plan_id)
        payload = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(payload, encoding="utf-8")
        else:
            sys.stdout.write(payload)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"bdfs-native-runner: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
