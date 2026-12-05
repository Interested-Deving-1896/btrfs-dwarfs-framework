# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline tests for BDFS parallel runtime and userspace chainload planning."""
import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-runtime-plan.py"
SPEC = importlib.util.spec_from_file_location("bdfs_runtime_plan", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def runtime(runtime_id, profile="full-linux", revision="abcdef0123456", **overrides):
    value = {
        "runtime_id": runtime_id, "profile_id": profile,
        "runtime_class": "container" if profile != "artifact-only" else "artifact",
        "revision": revision, "architecture": "x86_64", "abi": "gnu",
        "os_family": "linux", "kernel_family": "linux", "kernel_abi": "6.12-bdfs",
        "capabilities": ["btrfs", "dwarfs_fuse", "bdfs_kernel_blend"],
        "writable_state_id": "state-" + runtime_id,
    }
    if profile == "userspace-fuse":
        value["capabilities"] = ["dwarfs_fuse"]
        value["kernel_family"] = None
        value["kernel_abi"] = None
    if profile == "artifact-only":
        value["artifact_sha256"] = "a" * 64
        value["kernel_family"] = None
        value["kernel_abi"] = None
    value.update(overrides)
    return value


def document():
    source = runtime("runtime-a", revision="source123")
    target = runtime("runtime-b", profile="userspace-fuse", revision="target123",\n                     kernel_family="linux", kernel_abi="6.12-bdfs",\n                     artifact_sha256="a" * 64)
    return {
        "schema_version": "1.0", "operation_id": "bdfs-op-001",
        "max_parallelism": 2, "max_hops": 3,
        "runtimes": [source, target],
        "handoffs": [{
            "source_runtime_id": "runtime-a", "target_runtime_id": "runtime-b",
            "source_revision": "source123", "target_revision": "target123",
            "target_artifact_sha256": "a" * 64, "phase": "userspace",
        }],
    }


class RuntimePlanTests(unittest.TestCase):
    def test_plan_is_deterministic_and_never_activates(self):
        first = MODULE.build_plan(document())
        self.assertEqual(first, MODULE.build_plan(document()))
        self.assertTrue(first["plan_only"])
        self.assertFalse(first["activation_enabled"])
        self.assertFalse(first["host_mutation_enabled"])
        self.assertFalse(first["incus_provisioning_enabled"])
        self.assertEqual(first["handoffs"][0]["phase"], "userspace")

    def test_profiles_keep_filesystem_and_kernel_capabilities_distinct(self):
        doc = document()
        bad = runtime("bad-full", capabilities=["dwarfs_fuse", "bdfs_kernel_blend"])
        doc["runtimes"] = [bad]
        doc["handoffs"] = []
        with self.assertRaises(MODULE.RuntimePlanError):
            MODULE.build_plan(doc)
        bad_fuse = runtime("bad-fuse", profile="userspace-fuse",
                           capabilities=["dwarfs_fuse", "bdfs_kernel_blend"],
                           kernel_family=None, kernel_abi=None)
        doc["runtimes"] = [bad_fuse]
        with self.assertRaises(MODULE.RuntimePlanError):
            MODULE.build_plan(doc)

    def test_parallel_writable_state_requires_same_explicit_contract(self):
        doc = document()
        left = runtime("left", writable_state_id="shared")
        right = runtime("right", writable_state_id="shared")
        doc["runtimes"] = [left, right]
        doc["handoffs"] = []
        with self.assertRaises(MODULE.RuntimePlanError):
            MODULE.build_plan(doc)
        contract = {"group_id": "shared-group", "contract_ref": "contract://shared-state/v1"}
        left["shared_writable_state"] = contract
        right["shared_writable_state"] = contract
        self.assertEqual(len(MODULE.build_plan(doc)["parallel_runtime_ids"]), 2)

    def test_chainload_rejects_digest_revision_abi_and_cycle_errors(self):
        doc = document()
        doc["handoffs"][0]["target_artifact_sha256"] = "bad"
        with self.assertRaises(MODULE.RuntimePlanError):
            MODULE.build_plan(doc)
        doc = document()
        doc["handoffs"][0]["target_revision"] = "wrongrev"
        with self.assertRaises(MODULE.RuntimePlanError):
            MODULE.build_plan(doc)
        doc = document()
        doc["handoffs"].append({
            "source_runtime_id": "runtime-b", "target_runtime_id": "runtime-a",
            "source_revision": "target123", "target_revision": "source123",
            "target_artifact_sha256": "b" * 64, "phase": "userspace",
        })
        with self.assertRaises(MODULE.RuntimePlanError):
            MODULE.build_plan(doc)

    def test_artifact_only_cannot_claim_container_execution(self):
        doc = document()
        doc["runtimes"] = [runtime("artifact", profile="artifact-only",
                                  runtime_class="container")]
        doc["handoffs"] = []
        with self.assertRaises(MODULE.RuntimePlanError):
            MODULE.build_plan(doc)

    def test_parallelism_and_hop_limits_are_bounded(self):
        doc = document()
        doc["max_parallelism"] = 1
        with self.assertRaises(MODULE.RuntimePlanError):
            MODULE.build_plan(doc)
        doc = document()
        doc["max_hops"] = 17
        with self.assertRaises(MODULE.RuntimePlanError):
            MODULE.build_plan(doc)


if __name__ == "__main__":
    unittest.main()
