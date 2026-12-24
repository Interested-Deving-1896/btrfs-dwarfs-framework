import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "integrations" / "agnostic-app-project"))
import isolation


class DisposableIncusVmAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads(
            (ROOT / "examples/agnostic-app-project/isolation-policy.json").read_text()
        )

    def test_policy_emits_plan_without_claiming_execution_or_enforcement(self):
        plan = isolation.admission_plan(self.policy)
        self.assertEqual(plan["mode"], "plan-only")
        self.assertFalse(plan["execution_performed"])
        self.assertFalse(plan["host_enforcement_verified"])
        self.assertEqual(len(plan["policy_sha256"]), 64)

    def test_rejects_privileged_host_access_and_network_egress(self):
        mutations = (
            lambda p: p["security"].update(privileged=True),
            lambda p: p["security"].update(host_devices=["/dev"]),
            lambda p: p["security"].update(host_mounts=["/"]),
            lambda p: p["security"].update(runtime_sockets=["/run/incus"]),
            lambda p: p["security"].update(credentials=["token"]),
            lambda p: p["security"].update(network_egress="allow"),
        )
        for mutate in mutations:
            policy = copy.deepcopy(self.policy)
            mutate(policy)
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                isolation.validate_policy(policy)

    def test_requires_disposable_guest_and_cleanup(self):
        mutations = (
            lambda p: p.update(disposable=False),
            lambda p: p.update(guest_kernel=False),
            lambda p: p.update(unprivileged=False),
            lambda p: p["cleanup"].update(destroy_vm_after_run=False),
            lambda p: p["cleanup"].update(retain_quarantined_artifacts=False),
        )
        for mutate in mutations:
            policy = copy.deepcopy(self.policy)
            mutate(policy)
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                isolation.validate_policy(policy)

    def test_rejects_unbounded_or_invalid_resources(self):
        for value in (0, -1, True, 65):
            policy = copy.deepcopy(self.policy)
            policy["resources"]["cpu_limit"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                isolation.validate_policy(policy)

    def test_rejects_unknown_fields_and_missing_nested_controls(self):
        policy = copy.deepcopy(self.policy)
        policy["security"]["shell"] = "untrusted"
        with self.assertRaises(ValueError):
            isolation.validate_policy(policy)
        policy = copy.deepcopy(self.policy)
        del policy["artifacts"]["sha256_required"]
        with self.assertRaises(ValueError):
            isolation.validate_policy(policy)


if __name__ == "__main__":
    unittest.main()
