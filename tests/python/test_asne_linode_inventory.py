import importlib.util
import json
import unittest
from pathlib import Path

MODULE_PATH = (
    Path(__file__).resolve().parents[2]
    / "integrations" / "agnostic-sovereign-network-engine"
    / "adapters" / "linode_inventory.py"
)
SPEC = importlib.util.spec_from_file_location("asne_linode_inventory", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
API_ROOT = MODULE.API_ROOT
LinodeInventoryError = MODULE.LinodeInventoryError
inspect_instances = MODULE.inspect_instances


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, _limit):
        return self.payload


class LinodeInventoryAdapterTests(unittest.TestCase):
    def test_reads_bounded_sanitized_inventory(self):
        seen = []

        def opener(request, timeout):
            seen.append((request, timeout))
            return FakeResponse({
                "pages": 1,
                "data": [{
                    "id": 42, "label": "test-node", "region": "ca-central",
                    "type": "g6-standard-1", "status": "running",
                    "ipv4": ["192.0.2.10"], "root_pass": "must-not-leak",
                }],
            })

        result = inspect_instances("test-token", opener=opener)
        self.assertEqual(result["instance_count"], 1)
        self.assertEqual(result["instances"][0]["id"], 42)
        self.assertNotIn("ipv4", result["instances"][0])
        self.assertNotIn("root_pass", result["instances"][0])
        self.assertEqual(seen[0][0].get_method(), "GET")
        self.assertEqual(seen[0][1], 10)
        self.assertEqual(seen[0][0].full_url.split("?")[0], f"{API_ROOT}/linode/instances")

    def test_requires_credential(self):
        with self.assertRaises(LinodeInventoryError):
            inspect_instances("", opener=lambda *_args, **_kwargs: self.fail("network called"))

    def test_rejects_non_official_endpoint(self):
        with self.assertRaises(LinodeInventoryError):
            inspect_instances("token", api_root="http://localhost")

    def test_rejects_unbounded_pagination(self):
        def opener(*_args, **_kwargs):
            return FakeResponse({"pages": 6, "data": []})

        with self.assertRaises(LinodeInventoryError):
            inspect_instances("token", opener=opener)

    def test_never_returns_credentials(self):
        def opener(*_args, **_kwargs):
            return FakeResponse({"pages": 1, "data": []})

        result = inspect_instances("super-secret", opener=opener)
        self.assertNotIn("super-secret", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
