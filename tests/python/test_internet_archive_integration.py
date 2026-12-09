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


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


class InternetArchiveAdapterTests(unittest.TestCase):
    def test_metadata_uses_encoded_identifier_and_get_only(self):
        with patch.object(IA, "urlopen", return_value=FakeResponse({"metadata": {"title": "Example"}})) as opener:
            result = IA.get_metadata("item/with space")
        request = opener.call_args.args[0]
        self.assertEqual(result["metadata"]["title"], "Example")
        self.assertEqual(request.method, "GET")
        self.assertIn("item%2Fwith%20space", request.full_url)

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

    def test_cli_does_not_offer_mutating_commands(self):
        parser = IA._parser()
        commands = parser._subparsers._group_actions[0].choices
        self.assertEqual(set(commands), {"metadata", "search", "files"})


if __name__ == "__main__":
    unittest.main()
