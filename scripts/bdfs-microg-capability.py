#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Resolve MicroG host/runtime capability without executing or probing a target."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
RUNTIME_KINDS = {"native-android", "android-container", "android-vm", "compatibility-layer", "qualified-adapter", "none"}
REQUIRED = {"schema_version", "target_id", "host", "runtime", "required_apis", "policy"}

def load_target(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read target: {exc}") from exc
    if not isinstance(data, dict) or set(data) != REQUIRED:
        raise ValueError("target must contain exactly: " + ", ".join(sorted(REQUIRED)))
    if data["schema_version"] != "1.0" or not isinstance(data["target_id"], str) or not ID.fullmatch(data["target_id"]):
        raise ValueError("unsupported schema_version or invalid target_id")
    host = data["host"]
    if not isinstance(host, dict) or set(host) != {"os", "release", "architecture", "form"}:
        raise ValueError("host must declare os, release, architecture, and form")
    if any(not isinstance(host[k], str) or not host[k] for k in ("os", "release")):
        raise ValueError("host os and release must be non-empty strings")
    if host["architecture"] not in {"x86_64", "x86", "arm64", "armv7", "riscv64", "other"}:
        raise ValueError("unsupported host architecture")
    if host["form"] not in {"bare-metal", "image", "container", "vm", "device", "workspace"}:
        raise ValueError("unsupported host form")
    runtime = data["runtime"]
    if not isinstance(runtime, dict) or not {"kind", "qualified", "exposed_apis", "adapter_id"}.issubset(runtime) or set(runtime) - {"kind", "qualified", "exposed_apis", "adapter_id", "android_api_level"}:
        raise ValueError("runtime must declare kind, qualified, exposed_apis, and adapter_id")
    if runtime["kind"] not in RUNTIME_KINDS or not isinstance(runtime["qualified"], bool):
        raise ValueError("invalid runtime kind or qualification flag")
    if not isinstance(runtime["exposed_apis"], list) or any(not isinstance(x, str) or not ID.fullmatch(x) for x in runtime["exposed_apis"]):
        raise ValueError("runtime.exposed_apis must contain valid API identifiers")
    if len(set(runtime["exposed_apis"])) != len(runtime["exposed_apis"]):
        raise ValueError("runtime.exposed_apis contains duplicates")
    if runtime["adapter_id"] is not None and (not isinstance(runtime["adapter_id"], str) or not ID.fullmatch(runtime["adapter_id"])):
        raise ValueError("adapter_id must be null or a stable identifier")
    api_level = runtime.get("android_api_level")
    if api_level is not None and (isinstance(api_level, bool) or not isinstance(api_level, int) or api_level < 1):
        raise ValueError("android_api_level must be a positive integer or null")
    apis = data["required_apis"]
    if not isinstance(apis, list) or not apis or any(not isinstance(x, str) or not ID.fullmatch(x) for x in apis) or len(set(apis)) != len(apis):
        raise ValueError("required_apis must be a non-empty unique list of API identifiers")
    policy = data["policy"]
    if not isinstance(policy, dict) or set(policy) != {"source_pinned", "license_reviewed", "provenance_verified", "security_approved"} or any(not isinstance(v, bool) for v in policy.values()):
        raise ValueError("policy must contain four boolean admission gates")
    return data

def resolve(target: dict[str, Any]) -> dict[str, Any]:
    runtime = target["runtime"]
    policy = target["policy"]
    failed = sorted(k for k, ok in policy.items() if not ok)
    if failed:
        status, reason = "blocked", "admission policy gates failed: " + ", ".join(failed)
    elif runtime["kind"] == "none":
        status, reason = "unsupported", "target declares no Android API runtime or compatible adapter"
    elif not runtime["qualified"]:
        status, reason = "adapter-required", "runtime is declared but has not been qualified for MicroG"
    else:
        missing = sorted(set(target["required_apis"]) - set(runtime["exposed_apis"]))
        if missing:
            status, reason = "partial", "runtime does not declare all required APIs: " + ", ".join(missing)
        elif runtime["kind"] != "native-android" and not runtime["adapter_id"]:
            status, reason = "adapter-required", "non-native Android runtime requires a stable qualified adapter_id"
        else:
            status, reason = "supported", "declared runtime exposes every required API; external evidence remains mandatory"
    return {
      "schema_version":"1.0", "target_id":target["target_id"], "status":status, "reason":reason,
      "host":target["host"], "runtime_kind":runtime["kind"], "adapter_id":runtime["adapter_id"],
      "required_apis":sorted(target["required_apis"]),
      "missing_apis":sorted(set(target["required_apis"]) - set(runtime["exposed_apis"])),
      "qualification":"declared-only" if status in {"supported","partial"} else "not-qualified",
      "plan_only":True, "executable":False, "execution_performed":False,
      "release_action":"continue-to-evidence-gated-build" if status == "supported" else "stop-microg-path"
    }

def main(argv: list[str] | None = None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target",required=True,type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(argv)
    try:
        output=json.dumps(resolve(load_target(args.target)),indent=2,sort_keys=True)+"\n"
        if args.output:
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(output,encoding="utf-8")
        else:
            sys.stdout.write(output)
    except (OSError,ValueError) as exc:
        print(f"bdfs-microg-capability: {exc}",file=sys.stderr)
        return 1
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
