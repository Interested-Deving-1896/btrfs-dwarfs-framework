"""Plan-only admission checks for disposable Incus VM build isolation.

This module validates policy declarations. It does not create, start, or destroy
VMs and does not prove that a host enforces the declared controls.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

TOP_LEVEL = {"schema_version", "backend", "disposable", "guest_kernel",
             "unprivileged", "source", "security", "resources", "cleanup",
             "artifacts"}
NESTED = {
    "source": {"immutable_revision", "detached_checkout"},
    "security": {"privileged", "host_devices", "host_mounts",
                 "runtime_sockets", "credentials", "network_egress"},
    "resources": {"cpu_limit", "memory_mib", "disk_mib", "timeout_seconds"},
    "cleanup": {"destroy_vm_after_run", "retain_quarantined_artifacts"},
    "artifacts": {"quarantine_until_attested", "sha256_required"},
}


def validate_policy(policy):
    if not isinstance(policy, dict):
        raise ValueError("policy must be a JSON object")
    unknown = sorted(set(policy) - TOP_LEVEL)
    if unknown:
        raise ValueError("unsupported policy field(s): " + ", ".join(unknown))
    required = TOP_LEVEL
    missing = sorted(required - set(policy))
    if missing:
        raise ValueError("missing policy field(s): " + ", ".join(missing))
    for key, allowed in NESTED.items():
        value = policy[key]
        if not isinstance(value, dict):
            raise ValueError(key + " must be an object")
        extra = sorted(set(value) - allowed)
        if extra:
            raise ValueError(key + " contains unsupported field(s): " + ", ".join(extra))
        absent = sorted(allowed - set(value))
        if absent:
            raise ValueError(key + " missing field(s): " + ", ".join(absent))

    if policy["schema_version"] != "1.0" or policy["backend"] != "incus-vm":
        raise ValueError("unsupported isolation policy version or backend")
    for key in ("disposable", "guest_kernel", "unprivileged"):
        if policy[key] is not True:
            raise ValueError(key + " must be true")
    source = policy["source"]
    if source["immutable_revision"] is not True or source["detached_checkout"] is not True:
        raise ValueError("source must be immutable and checked out detached")
    security = policy["security"]
    if security["privileged"] is not False:
        raise ValueError("privileged execution is forbidden")
    for key in ("host_devices", "host_mounts", "runtime_sockets", "credentials"):
        if not isinstance(security[key], list) or security[key]:
            raise ValueError(key + " must be an empty array")
    if security["network_egress"] != "deny":
        raise ValueError("network egress must be denied")
    resources = policy["resources"]
    for key in ("cpu_limit", "memory_mib", "disk_mib", "timeout_seconds"):
        value = resources[key]
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError("resources." + key + " must be a positive integer")
    if resources["cpu_limit"] > 64 or resources["memory_mib"] > 262144 or resources["disk_mib"] > 1048576 or resources["timeout_seconds"] > 86400:
        raise ValueError("resource limit exceeds the policy ceiling")
    for section, key in (("cleanup", "destroy_vm_after_run"),
                         ("cleanup", "retain_quarantined_artifacts"),
                         ("artifacts", "quarantine_until_attested"),
                         ("artifacts", "sha256_required")):
        if policy[section][key] is not True:
            raise ValueError(section + "." + key + " must be true")
    return policy


def admission_plan(policy):
    validate_policy(policy)
    canonical = json.dumps(policy, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {
        "mode": "plan-only",
        "backend": "incus-vm",
        "admission": "policy-declared-controls-satisfied",
        "policy_sha256": hashlib.sha256(canonical).hexdigest(),
        "actions": ["verify-host-vm-capability", "create-disposable-vm",
                    "verify-guest-policy", "mount-immutable-source-read-only",
                    "run-allowlisted-adapter", "quarantine-and-hash-artifacts",
                    "destroy-disposable-vm", "emit-host-and-guest-evidence"],
        "execution_performed": False,
        "host_enforcement_verified": False
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy")
    args = parser.parse_args(argv)
    try:
        policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
        print(json.dumps(admission_plan(policy), indent=2, sort_keys=True))
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print("agnostic-app-project-isolation: " + str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
