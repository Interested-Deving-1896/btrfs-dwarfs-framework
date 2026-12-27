import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "integrations" / "agnostic-sovereign-network-engine" / "adapters" / "zerotier_statuspage.py"
FIXTURE = ROOT / "integrations" / "agnostic-sovereign-network-engine" / "fixtures" / "zerotier-statuspage-summary.json"
SPEC = importlib.util.spec_from_file_location("asne_zerotier_statuspage", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FakeResponse:
    def __init__(self, payload, url=MODULE.STATUS_URL):
        self.payload = payload
        self.url = url

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, limit):
        return self.payload[:limit]

    def geturl(self):
        return self.url


class ZeroTierStatuspageCollectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture_bytes = FIXTURE.read_bytes()
        cls.fixture = json.loads(cls.fixture_bytes)

    def test_normalizes_public_snapshot_and_records_provenance(self):
        seen = []
        def opener(request, timeout):
            seen.append((request, timeout))
            return FakeResponse(self.fixture_bytes)

        result = MODULE.inspect_public_status(opener=opener, retrieved_at="2026-12-26T12:00:00+00:00")
        self.assertEqual(result["provider"], "zerotier")
        self.assertEqual(result["mode"], "read-only")
        self.assertEqual(result["status"]["indicator"], "none")
        self.assertIn("Controller Pool", [c["name"] for c in result["components"]])
        self.assertEqual(len(result["raw_sha256"]), 64)
        self.assertEqual(result["retrieved_at"], "2026-12-26T12:00:00+00:00")
        self.assertEqual(seen[0][0].get_method(), "GET")
        self.assertEqual(seen[0][1], MODULE.TIMEOUT_SECONDS)
        self.assertNotIn("Authorization", seen[0][0].header_items())

    def test_rejects_redirect_to_untrusted_host_before_following_it(self):
        from urllib.request import Request
        handler = MODULE._SameHostRedirectHandler()
        with self.assertRaises(MODULE.ZeroTierStatusError):
            handler.redirect_request(
                Request(MODULE.STATUS_URL), None, 302, "Found", {},
                "https://evil.example/summary.json",
            )

    def test_allows_https_redirect_within_approved_origin(self):
        from urllib.request import Request
        handler = MODULE._SameHostRedirectHandler()
        redirected = handler.redirect_request(
            Request(MODULE.STATUS_URL), None, 302, "Found", {},
            "https://status.zerotier.com/api/v2/summary.json?fresh=1",
        )
        self.assertEqual(redirected.full_url, "https://status.zerotier.com/api/v2/summary.json?fresh=1")

    def test_rejects_unknown_component_state(self):
        payload = json.loads(self.fixture_bytes)
        payload["components"][0]["status"] = "unexpected"
        with self.assertRaises(MODULE.ZeroTierStatusError):
            MODULE._validate_payload(payload)

    def test_rejects_missing_status_envelope(self):
        with self.assertRaises(MODULE.ZeroTierStatusError):
            MODULE._validate_payload({"page": {}, "components": [], "incidents": []})

    def test_rejects_oversized_response(self):
        def opener(request, timeout):
            return FakeResponse(b"x" * (MODULE.MAX_RESPONSE_BYTES + 1))
        with self.assertRaises(MODULE.ZeroTierStatusError):
            MODULE.inspect_public_status(opener=opener)

    def test_error_does_not_echo_request_or_response_secrets(self):
        def opener(*_args, **_kwargs):
            raise OSError("Bearer highly-sensitive-token")
        with self.assertRaises(MODULE.ZeroTierStatusError) as caught:
            MODULE.inspect_public_status(opener=opener)
        self.assertNotIn("highly-sensitive-token", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
