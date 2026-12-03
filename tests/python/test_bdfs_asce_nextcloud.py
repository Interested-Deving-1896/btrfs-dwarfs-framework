import importlib.util
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "bdfs_asce_nextcloud", ROOT / "scripts" / "bdfs-asce-nextcloud.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, limit):
        return self.payload[:limit]


class FakeOpener:
    def __init__(self, payload):
        self.payload = payload
        self.request = None
        self.timeout = None

    def open(self, request, timeout):
        self.request = request
        self.timeout = timeout
        return FakeResponse(self.payload)


class NextcloudDiscoveryTests(unittest.TestCase):
    def test_endpoint_requires_https_and_rejects_credentials(self):
        for endpoint in (
            "http://cloud.example.test",
            "https://user:pass@cloud.example.test",
            "https://cloud.example.test/?token=x",
            "https://cloud.example.test/a/../b",
            "https://cloud.example.test/a/%2e%2e/b",
            "https://cloud.example.test/a%2fb",
            "https://cloud.example.test/a%5Cb",
            "https://cloud.example.test/a%00b",
            "https://cloud.example.test/a%7fb",
            "https://cloud.example.test/a%25%32%65%25%32%65/b",
            "https://cloud.example.test/a/%zz",
            "https://cloud.example.test:",
            "https://cloud.example.test\\\\evil",
            "https://bad host.example.test",
        ):
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(MODULE.NextcloudDiscoveryError):
                    MODULE.validate_endpoint(endpoint)

    def test_endpoint_accepts_safe_subpath_and_normalizes_trailing_slash(self):
        self.assertEqual(
            MODULE.validate_endpoint("https://cloud.example.test/nextcloud/"),
            "https://cloud.example.test/nextcloud",
        )

    def test_discovery_is_single_unauthenticated_status_request(self):
        payload = json.dumps({
            "installed": True,
            "version": "31.0.4.1",
            "productname": "Nextcloud",
        }).encode()
        opener = FakeOpener(payload)
        with patch.object(MODULE.urllib.request, "build_opener", return_value=opener) as build_opener:
            result = MODULE.discover("https://cloud.example.test/nextcloud")
        self.assertEqual(len(build_opener.call_args.args), 2)
        self.assertIsInstance(build_opener.call_args.args[0], MODULE.urllib.request.ProxyHandler)
        self.assertEqual(build_opener.call_args.args[0].proxies, {})
        self.assertIsInstance(build_opener.call_args.args[1], MODULE._NoRedirect)
        self.assertEqual(result["version"], "31.0.4.1")
        self.assertFalse(result["authenticated"])
        self.assertFalse(result["user_content_accessed"])
        self.assertEqual(opener.request.full_url, "https://cloud.example.test/nextcloud/status.php")
        self.assertEqual(opener.request.get_method(), "GET")
        self.assertEqual(opener.timeout, MODULE.DEFAULT_TIMEOUT)

    def test_rejects_uninstalled_or_indeterminate_server(self):
        opener = FakeOpener(b'{"installed": false, "version": "31.0"}')
        with patch.object(MODULE.urllib.request, "build_opener", return_value=opener):
            with self.assertRaises(MODULE.NextcloudDiscoveryError):
                MODULE.discover("https://cloud.example.test")

    def test_rejects_oversized_response(self):
        opener = FakeOpener(b"x" * (MODULE.MAX_RESPONSE_BYTES + 1))
        with patch.object(MODULE.urllib.request, "build_opener", return_value=opener):
            with self.assertRaisesRegex(MODULE.NextcloudDiscoveryError, "size limit"):
                MODULE.discover("https://cloud.example.test")

    def test_rejects_excessive_timeout(self):
        with self.assertRaisesRegex(MODULE.NextcloudDiscoveryError, "timeout"):
            MODULE.discover("https://cloud.example.test", timeout=11)


if __name__ == "__main__":
    unittest.main()
