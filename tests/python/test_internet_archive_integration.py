"""Tests for the read-only BDFS Internet Archive adapter."""
import importlib.util
import json
import pathlib
import unittest
from unittest.mock import patch

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "integrations" / "internet-archive" / "bdfs-internet-archive.py"
SPEC = importlib.util.spec_from_file_location("bdfs_internet_archive", SCRIPT)
IA = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(IA)


class FakeHeaders(dict):
    def get(self, key, default=None):
        return super().get(key, default)


class FakeResponse:
    def __init__(self, payload, content_length=None):
        self.payload = json.dumps(payload).encode("utf-8")
        self.headers = FakeHeaders()
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, size=-1):
        return self.payload if size < 0 else self.payload[:size]


class InternetArchiveAdapterTests(unittest.TestCase):
    def test_metadata_uses_encoded_identifier_and_get_only(self):
        with patch.object(IA, "urlopen", return_value=FakeResponse({"metadata": {"title": "Example"}})) as opener:
            result = IA.get_metadata("item/with space")
        request = opener.call_args.args[0]
        self.assertEqual(result["metadata"]["title"], "Example")
        self.assertEqual(request.method, "GET")
        self.assertIn("item%2Fwith%20space", request.full_url)
        self.assertEqual(opener.call_args.kwargs["timeout"], IA.DEFAULT_TIMEOUT)

    def test_search_limits_rows_and_requests_json(self):
        payload = {"response": {"docs": [{"identifier": "example"}]}}
        with patch.object(IA, "urlopen", return_value=FakeResponse(payload)) as opener:
            result = IA.search_items("mediatype:software", rows=10, page=2)
        self.assertEqual(result, payload)
        self.assertIn("output=json", opener.call_args.args[0].full_url)
        with self.assertRaises(ValueError):
            IA.search_items("software", rows=101)

    def test_file_catalogue_is_bounded_to_known_metadata_fields(self):
        payload = {"files": [
            {"name": "disk.img", "size": "12", "md5": "abc", "private_token": "never-copy"},
            "malformed",
        ]}
        with patch.object(IA, "get_metadata", return_value=payload):
            result = IA.list_files("sample")
        self.assertEqual(result["count"], 1)
        self.assertNotIn("private_token", result["files"][0])

    def test_empty_identifiers_and_queries_are_rejected(self):
        with self.assertRaises(ValueError):
            IA.get_metadata(" ")
        with self.assertRaises(ValueError):
            IA.search_items(" ")

    def test_response_size_is_bounded(self):
        with patch.object(IA, "urlopen", return_value=FakeResponse({}, IA.MAX_RESPONSE_BYTES + 1)):
            with self.assertRaisesRegex(IA.ArchiveError, "exceeds"):
                IA._get_json("https://archive.org/metadata/example")
        oversized = {"payload": "x" * IA.MAX_RESPONSE_BYTES}
        with patch.object(IA, "urlopen", return_value=FakeResponse(oversized)):
            with self.assertRaisesRegex(IA.ArchiveError, "exceeds"):
                IA._get_json("https://archive.org/metadata/example")

    def test_timeout_is_bounded(self):
        for timeout in (0, IA.MAX_TIMEOUT + 1):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                IA._get_json("https://archive.org/metadata/example", timeout=timeout)

    def test_non_object_json_is_rejected(self):
        response = FakeResponse(["not", "an", "object"])
        with patch.object(IA, "urlopen", return_value=response):
            with self.assertRaisesRegex(IA.ArchiveError, "non-object"):
                IA._get_json("https://archive.org/metadata/example")

    def test_cli_does_not_offer_mutating_commands(self):
        parser = IA._parser()
        commands = parser._subparsers._group_actions[0].choices
        self.assertEqual(set(commands), {"metadata", "search", "files"})


if __name__ == "__main__":
    unittest.main()
