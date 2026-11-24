#!/usr/bin/env python3
"""Read-only BDFS integrations API adapter; no network or mutation operations."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parents[3]
REGISTRY = Path(os.environ.get(
    "BDFS_INTEGRATION_REGISTRY",
    ROOT / "integrations/registry/integrations.json",
))
VALIDATOR = ROOT / "scripts/validate-integration-registry.py"


def emit(ok: bool, data=None, error=None, code=200):
    """Emit the stable JSON envelope; code is an application code, not HTTP status."""
    payload = {"ok": ok, "code": code}
    if ok:
        payload["data"] = data
    else:
        payload["error"] = error
    print(json.dumps(payload, sort_keys=True))


def load_registry():
    try:
        doc = json.loads(REGISTRY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"registry unavailable or invalid: {exc}") from exc
    if doc.get("registry_id") != "bdfs-integrations":
        raise RuntimeError("unexpected registry identity")
    if doc.get("authority", {}).get("mode") != "read-only-inventory":
        raise RuntimeError("registry authority mode is not read-only-inventory")
    return doc


def query():
    return {key: values[-1] for key, values in parse_qs(
        os.environ.get("QUERY_STRING", ""), keep_blank_values=False
    ).items()}


def main():
    operation = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        doc = load_registry()
        entries = doc.get("entries", [])
        params = query()
        if operation == "list":
            result = {
                "registry_id": doc["registry_id"],
                "schema_version": doc["schema_version"],
                "authority": doc["authority"],
                "count": len(entries),
                "entries": entries,
            }
        elif operation == "inspect":
            entry_id = params.get("id", "")
            matches = [entry for entry in entries if entry.get("id") == entry_id]
            if not matches:
                emit(False, error=f"integration not found: {entry_id}", code=404)
                return 0
            result = matches[0]
        elif operation in {"provenance", "compatibility"}:
            entry_id = params.get("id", "")
            matches = [entry for entry in entries if entry.get("id") == entry_id]
            if not matches:
                emit(False, error=f"integration not found: {entry_id}", code=404)
                return 0
            field = "provenance" if operation == "provenance" else "compatibility"
            result = {"id": entry_id, field: matches[0].get(field, {})}
        elif operation == "status":
            result = {
                "count": len(entries),
                "lifecycle": dict(Counter(e.get("lifecycle", "unknown") for e in entries)),
                "provenance": dict(Counter(e.get("provenance", {}).get("status", "unknown") for e in entries)),
                "compatibility": dict(Counter(e.get("compatibility", {}).get("status", "unknown") for e in entries)),
                "validation": dict(Counter(e.get("validation", {}).get("status", "unknown") for e in entries)),
                "authority_mode": doc["authority"]["mode"],
            }
        elif operation == "validate":
            result = subprocess.run(
                [sys.executable, str(VALIDATOR), str(REGISTRY)],
                cwd=ROOT, text=True, capture_output=True, check=False,
            )
            emit(result.returncode == 0, data={"exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr} if result.returncode == 0 else None,
                 error=None if result.returncode == 0 else {"exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr},
                 code=200 if result.returncode == 0 else 409)
            return 0
        else:
            emit(False, error="unsupported read-only operation", code=400)
            return 0
        emit(True, data=result)
    except RuntimeError as exc:
        emit(False, error=str(exc), code=500)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
