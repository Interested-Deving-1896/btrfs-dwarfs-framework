import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas/userspace-artifact-manifest-v1.schema.json"
FIXTURE = ROOT / "tests/fixtures/userspace-artifact-manifest-not-produced-v1.json"
VALIDATOR = ROOT / "scripts/validate-userspace-artifact-manifest.py"


class ArtifactManifestTests(unittest.TestCase):
    def setUp(self):
        from jsonschema import Draft202012Validator, FormatChecker
        self.schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        self.manifest = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.validator = Draft202012Validator(self.schema, format_checker=FormatChecker())

    def test_schema_and_not_produced_fixture(self):
        from jsonschema import Draft202012Validator
        Draft202012Validator.check_schema(self.schema)
        self.assertEqual([], list(self.validator.iter_errors(self.manifest)))

    def test_available_requires_artifact_and_provenance(self):
        item = copy.deepcopy(self.manifest)
        item["artifact_state"] = "available"
        self.assertTrue(list(self.validator.iter_errors(item)))

    def test_available_provenance_requires_commit_identity(self):
        item = copy.deepcopy(self.manifest)
        item["artifact_state"] = "available"
        item["artifact"] = {"uri":"https://artifacts.example.invalid/rootfs.tar.zst","media_type":"application/zstd","size_bytes":10,"sha256":"a"*64,"format":"tar.zst","compression":"zstd"}
        item["provenance"] = {"builder":{"name":"bdfs-builder","version":"1","image_digest":"sha256:"+"b"*64},"workflow_run":{"provider":"github-actions","run_id":"123","url":"https://github.com/example/repo/actions/runs/123","commit_sha":"c"*40},"source_revision":"d"*40,"recipe_digest":"sha256:"+"e"*64,"package_snapshot_digest":"sha256:"+"f"*64,"completed_at":"2026-12-09T00:00:00Z"}
        item["evidence"] = ["https://github.com/example/repo/actions/runs/123"]
        self.assertEqual([], list(self.validator.iter_errors(item)))
        del item["provenance"]["workflow_run"]["commit_sha"]
        self.assertTrue(list(self.validator.iter_errors(item)))

    def test_revoked_requires_reason_and_timestamp(self):
        item = copy.deepcopy(self.manifest)
        item["artifact_state"] = "revoked"
        self.assertTrue(list(self.validator.iter_errors(item)))

    def test_unknown_fields_fail_closed(self):
        item = copy.deepcopy(self.manifest)
        item["unreviewed"] = True
        self.assertTrue(list(self.validator.iter_errors(item)))

    def test_cli_accepts_not_produced_fixture(self):
        result = subprocess.run([sys.executable, str(VALIDATOR), str(FIXTURE)], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("state=not-produced", result.stdout)

    def test_cli_rejects_file_uri_for_available_artifact(self):
        item = copy.deepcopy(self.manifest)
        item["artifact_state"] = "available"
        item["artifact"] = {"uri":"file:///tmp/rootfs.tar","media_type":"application/x-tar","size_bytes":1,"sha256":"a"*64,"format":"tar","compression":"none"}
        item["provenance"] = {"builder":{"name":"bdfs-builder","version":"1","image_digest":"sha256:"+"b"*64},"workflow_run":{"provider":"github-actions","run_id":"123","url":"https://github.com/example/repo/actions/runs/123","commit_sha":"c"*40},"source_revision":"d"*40,"recipe_digest":"sha256:"+"e"*64,"package_snapshot_digest":"sha256:"+"f"*64,"completed_at":"2026-12-09T00:00:00Z"}
        item["evidence"] = ["https://github.com/example/repo/actions/runs/123"]
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".json") as stream:
            json.dump(item, stream); stream.flush()
            result = subprocess.run([sys.executable, str(VALIDATOR), stream.name], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(1, result.returncode)
        self.assertIn("only HTTPS or OCI", result.stderr)


if __name__ == "__main__":
    unittest.main()
