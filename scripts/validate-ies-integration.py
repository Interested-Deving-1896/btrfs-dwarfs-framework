#!/usr/bin/env python3
"""Validate the BDFS -> IES registration without contacting either runtime."""
from pathlib import Path
import sys

try:
    import yaml
except ImportError as exc:
    raise SystemExit("PyYAML is required: python3 -m pip install PyYAML") from exc

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "integrations" / "incus-engine-subsystem" / "integration.yml"


def validate(data):
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("schema_version must be integer 1")
    integration = data.get("integration")
    if not isinstance(integration, dict):
        raise ValueError("integration must be a mapping")
    if integration.get("id") != "incus-engine-subsystem":
        raise ValueError("unexpected integration id")
    provider = integration.get("provider")
    if not isinstance(provider, dict) or provider.get("repository") != "Interested-Deving-1896/Incus-Engine-Subsystem":
        raise ValueError("provider repository must identify the canonical IES repository")
    relationship = integration.get("relationship")
    if not isinstance(relationship, dict):
        raise ValueError("relationship must be a mapping")
    if relationship.get("mode") != "optional":
        raise ValueError("IES must remain an optional provider")
    if relationship.get("status") not in {"contract-only", "implemented", "verified"}:
        raise ValueError("unsupported relationship status")
    if relationship.get("runtime_api") != "not-published":
        raise ValueError("do not claim a runtime API until a versioned interface is published")
    if relationship.get("source_vendoring") is not False:
        raise ValueError("IES source must remain independently owned")
    safety = integration.get("safety")
    if not isinstance(safety, dict):
        raise ValueError("safety must be a mapping")
    for key in ("require_versioned_contract", "require_capability_negotiation",
                "fail_closed_on_unknown_contract", "preserve_local_incus_fallback"):
        if safety.get(key) is not True:
            raise ValueError(f"{key} must be true")
    if safety.get("delegate_operations") is not False:
        raise ValueError("runtime delegation must remain disabled until the IES API exists")
    return True


def main():
    try:
        data = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
        validate(data)
    except (OSError, yaml.YAMLError, ValueError) as exc:
        raise SystemExit(f"IES integration validation failed: {exc}") from exc
    print(f"Validated {MANIFEST.relative_to(ROOT)} (registration only; no runtime/API claim)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
