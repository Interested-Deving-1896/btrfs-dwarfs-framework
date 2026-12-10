import hashlib
import json
import tempfile
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path
from scripts.agnostic_handoff_stage import StageError, verify, stage_verified

class BdfsHandoffStageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "payload.bin"
        self.source.write_bytes(b"safe fixture")
        self.envelope = self.root / "handoff.json"
        self.data = {
            "schema_id": "org.openos.agnostic-handoff", "schema_version": "1.0.0",
            "handoff_id": str(uuid.uuid4()), "artifact": {
                "name": "payload.bin", "size_bytes": len(b"safe fixture"),
                "sha256": hashlib.sha256(b"safe fixture").hexdigest()
            },
            "authorization": {"decision": "approved", "policy_ref": "fixture-policy", "approval_ref": "fixture-approval"},
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        self.write_envelope()
        self.quarantine = self.root / "quarantine"
        self.quarantine.mkdir()
    def tearDown(self): self.tmp.cleanup()
    def write_envelope(self): self.envelope.write_text(json.dumps(self.data), encoding="utf-8")
    def test_verify_without_mutation(self):
        record = verify(self.envelope, self.source)
        self.assertEqual(record["sha256"], self.data["artifact"]["sha256"])
        self.assertEqual(list(self.quarantine.iterdir()), [])
    def test_size_mismatch_fails(self):
        self.data["artifact"]["size_bytes"] += 1; self.write_envelope()
        with self.assertRaises(StageError): verify(self.envelope, self.source)
    def test_digest_mismatch_fails(self):
        self.data["artifact"]["sha256"] = "0" * 64; self.write_envelope()
        with self.assertRaises(StageError): verify(self.envelope, self.source)
    def test_missing_approval_fails(self):
        self.data["authorization"]["decision"] = "read-only"; self.write_envelope()
        with self.assertRaises(StageError): verify(self.envelope, self.source)
    def test_stage_is_atomic_and_quarantined(self):
        record = verify(self.envelope, self.source)
        destination = stage_verified(record, self.source, self.quarantine)
        self.assertEqual(destination.read_bytes(), b"safe fixture")
        self.assertTrue(destination.parent == self.quarantine.resolve())
    def test_replay_does_not_overwrite(self):
        record = verify(self.envelope, self.source)
        destination = stage_verified(record, self.source, self.quarantine)
        destination.write_bytes(b"preserve")
        with self.assertRaises(StageError): stage_verified(record, self.source, self.quarantine)
        self.assertEqual(destination.read_bytes(), b"preserve")
    def test_symlink_source_rejected(self):
        link = self.root / "link.bin"; link.symlink_to(self.source)
        with self.assertRaises(StageError): verify(self.envelope, link)

if __name__ == "__main__": unittest.main()
