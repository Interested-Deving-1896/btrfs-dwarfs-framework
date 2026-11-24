import contextlib
import importlib.util
import io
import json
import os
import re
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).parents[2] / "integrations" / "fsa-api" / "adapters" / "registry_api.py"
SPEC = importlib.util.spec_from_file_location("bdfs_registry_api", MODULE_PATH)
API = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(API)


class RegistryApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(self.enterContext(__import__("tempfile").TemporaryDirectory()))
        self.registry = self.temp / "integrations.json"
        self.registry.write_text(json.dumps({
            "registry_id": "bdfs-integrations",
            "schema_version": "1.0.0",
            "authority": {"mode": "read-only-inventory"},
            "entries": [{
                "id": "sample",
                "lifecycle": "inventory-only",
                "provenance": {"status": "incomplete"},
                "compatibility": {"status": "unknown"},
                "validation": {"status": "not-run"}
            }]
        }), encoding="utf-8")
        self.old_registry = API.REGISTRY
        API.REGISTRY = self.registry

    def tearDown(self):
        API.REGISTRY = self.old_registry

    def invoke(self, operation, query="", token="test-secret", configured=True, api_key=""):
        env = {
            "QUERY_STRING": query,
            "BDFS_INTEGRATIONS_AUTH": "test-secret" if configured else "",
            "UAA_AUTH": "",
            "HTTP_AUTHORIZATION": f"Bearer {token}" if token else "",
            "HTTP_X_API_KEY": api_key,
        }
        output = io.StringIO()
        with patch.object(API.sys, "argv", ["registry_api.py", operation]), \
             patch.dict(os.environ, env), \
             contextlib.redirect_stdout(output):
            API.main()
        return json.loads(output.getvalue())

    def test_list_returns_inventory(self):
        response = self.invoke("list")
        self.assertTrue(response["ok"])
        self.assertEqual(response["code"], 200)
        self.assertEqual(response["data"]["count"], 1)

    def test_inspect_returns_selected_record(self):
        response = self.invoke("inspect", "id=sample")
        self.assertTrue(response["ok"])
        self.assertEqual(response["data"]["id"], "sample")

    def test_missing_record_is_not_found(self):
        response = self.invoke("inspect", "id=missing")
        self.assertFalse(response["ok"])
        self.assertEqual(response["code"], 404)

    def test_status_preserves_unverified_states(self):
        response = self.invoke("status")
        self.assertEqual(response["data"]["provenance"], {"incomplete": 1})
        self.assertEqual(response["data"]["compatibility"], {"unknown": 1})
        self.assertEqual(response["data"]["validation"], {"not-run": 1})

    def test_unknown_operation_is_rejected(self):
        response = self.invoke("mutate")
        self.assertFalse(response["ok"])
        self.assertEqual(response["code"], 400)

    def test_invalid_registry_returns_server_error_envelope(self):
        self.registry.write_text(json.dumps({"registry_id": "wrong"}), encoding="utf-8")
        response = self.invoke("list")
        self.assertFalse(response["ok"])
        self.assertEqual(response["code"], 500)

    def test_rejects_missing_credentials(self):
        response = self.invoke("list", token="")
        self.assertFalse(response["ok"])
        self.assertEqual(response["code"], 401)

    def test_fails_closed_when_no_server_token_is_configured(self):
        response = self.invoke("list", configured=False)
        self.assertFalse(response["ok"])
        self.assertEqual(response["code"], 503)

    def test_accepts_api_key_header(self):
        response = self.invoke("list", token="", api_key="test-secret")
        self.assertTrue(response["ok"])

    def test_route_manifest_is_get_only_authenticated_and_namespace_scoped(self):
        route_file = MODULE_PATH.parents[1] / "config" / "routes.yml"
        route_text = route_file.read_text(encoding="utf-8")
        route_paths = re.findall(r"^\s*- path:\s*(\S+)\s*$", route_text, re.MULTILINE)
        route_methods = re.findall(r"^\s*method:\s*(\S+)\s*$", route_text, re.MULTILINE)
        route_auth = re.findall(r"^\s*auth:\s*(\S+)\s*$", route_text, re.MULTILINE)
        self.assertEqual(len(route_paths), 6)
        self.assertEqual(len(route_methods), 6)
        self.assertEqual(len(route_auth), 6)
        self.assertTrue(all(path.startswith("/integrations") for path in route_paths))
        self.assertTrue(all(method == "GET" for method in route_methods))
        self.assertTrue(all(value == "true" for value in route_auth))


if __name__ == "__main__":
    unittest.main()
