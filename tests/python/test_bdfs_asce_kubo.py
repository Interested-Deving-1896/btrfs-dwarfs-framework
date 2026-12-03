import importlib.util
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "bdfs_asce_kubo", ROOT / "scripts" / "bdfs-asce-kubo.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class KuboHandler(BaseHTTPRequestHandler):
    requests_seen = []

    def do_POST(self):
        self.__class__.requests_seen.append(self.path)
        if self.path == "/api/v0/version":
            payload = {"Version": "0.30.0"}
        elif self.path == "/api/v0/id":
            payload = {"ID": "12D3KooWTestPeer"}
        elif self.path == "/api/v0/repo/stat":
            payload = {
                "RepoSize": 1024,
                "StorageMax": 4096,
                "NumObjects": 7,
                "RepoPath": "/private/home/.ipfs",
                "Version": "fs-repo@16",
            }
        else:
            self.send_error(404)
            return
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


class KuboDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), KuboHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.endpoint = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def setUp(self):
        KuboHandler.requests_seen.clear()

    def test_discovery_only_calls_version_and_id(self):
        result = MODULE.discover(self.endpoint)
        self.assertEqual(result["version"], "0.30.0")
        self.assertEqual(result["peer_id"], "12D3KooWTestPeer")
        self.assertTrue(result["read_only"])
        self.assertFalse(result["content_accessed"])
        self.assertEqual(
            KuboHandler.requests_seen,
            ["/api/v0/version", "/api/v0/id"],
        )

    def test_repository_inspection_returns_only_aggregate_counters(self):
        result = MODULE.inspect_repository(self.endpoint)
        self.assertEqual(
            result["repository_statistics"],
            {"reposize": 1024, "storagemax": 4096, "numobjects": 7},
        )
        self.assertEqual(result["repository_version"], "fs-repo@16")
        self.assertFalse(result["repository_path_exposed"])
        self.assertNotIn("RepoPath", json.dumps(result))
        self.assertEqual(KuboHandler.requests_seen, ["/api/v0/repo/stat"])

    def test_repository_inspection_rejects_invalid_counters(self):
        original = MODULE._rpc_json
        try:
            MODULE._rpc_json = lambda *_args: {
                "RepoSize": True, "StorageMax": 4096, "NumObjects": 7
            }
            with self.assertRaisesRegex(MODULE.KuboDiscoveryError, "RepoSize"):
                MODULE.inspect_repository(self.endpoint)
        finally:
            MODULE._rpc_json = original

    def test_rejects_non_loopback_hosts(self):
        for endpoint in (
            "http://example.com:5001",
            "http://192.0.2.10:5001",
            "https://127.0.0.1:5001",
        ):
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(MODULE.KuboDiscoveryError):
                    MODULE.validate_endpoint(endpoint)

    def test_rejects_hostnames_and_url_credentials(self):
        for endpoint in (
            "http://localhost:5001",
            "http://user:pass@127.0.0.1:5001",
            "http://127.0.0.1:5001/api/v0",
            "http://127.0.0.1:5001/?token=x",
        ):
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(MODULE.KuboDiscoveryError):
                    MODULE.validate_endpoint(endpoint)

    def test_rejects_excessive_timeout(self):
        with self.assertRaisesRegex(MODULE.KuboDiscoveryError, "timeout"):
            MODULE.discover(self.endpoint, timeout=11)


if __name__ == "__main__":
    unittest.main()
