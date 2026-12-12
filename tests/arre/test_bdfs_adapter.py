import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from integrations.arre.bdfs_adapter import (RecallAdapterError, restored_view, restored_view_from_journal, append_tombstone_journal, load_tombstone_journal)

SCOPE = "project:demo/workspace:alpha"
RECORD = {"id": "r1", "scope": SCOPE, "kind": "decision", "content": "keep", "provenance": {"source": "fixture"}}
STAMP = "2026-12-09T12:00:00Z"


class RestoreViewTests(unittest.TestCase):
    def test_restore_keeps_scoped_records(self):
        self.assertEqual(restored_view([RECORD], [], authorized_scope=SCOPE), [RECORD])

    def test_authoritative_tombstone_wins_over_rolled_back_snapshot(self):
        tombstone = {"id": "r1", "scope": SCOPE, "at": STAMP}
        self.assertEqual(restored_view([RECORD], [tombstone], authorized_scope=SCOPE), [])

    def test_other_scope_tombstone_does_not_delete_this_scope(self):
        tombstone = {"id": "r1", "scope": "project:other", "at": STAMP}
        self.assertEqual(restored_view([RECORD], [tombstone], authorized_scope=SCOPE), [RECORD])

    def test_foreign_scope_record_is_not_returned(self):
        foreign = dict(RECORD, scope="project:other")
        self.assertEqual(restored_view([RECORD, foreign], [], authorized_scope=SCOPE), [RECORD])

    def test_bad_tombstone_fails_closed(self):
        with self.assertRaises(RecallAdapterError):
            restored_view([RECORD], [{"id": "r1", "scope": SCOPE, "at": "not-a-date"}], authorized_scope=SCOPE)

    def test_duplicate_conflict_fails_closed(self):
        conflict = dict(RECORD, content="different")
        with self.assertRaisesRegex(RecallAdapterError, "conflicting"):
            restored_view([RECORD, conflict], [], authorized_scope=SCOPE)

    def test_versioned_record_requires_typed_metadata(self):
        versioned = dict(RECORD, schema_version="arre.record.v1", revision=1,
            owner={"principal": "user:fixture"}, scope_dimensions={"project": "demo"},
            retention={"policy": "explicit", "consent_recorded_at": STAMP},
            lifecycle="active", references=[], quality={"completeness": "complete"})
        self.assertEqual(restored_view([versioned], [], authorized_scope=SCOPE), [versioned])

    def test_versioned_expired_record_is_not_exposed(self):
        expired = dict(RECORD, schema_version="arre.record.v1", revision=1,
            owner={"principal": "user:fixture"}, scope_dimensions={"project": "demo"},
            retention={"policy": "explicit", "consent_recorded_at": STAMP},
            lifecycle="expired", references=[], quality={})
        self.assertEqual(restored_view([expired], [], authorized_scope=SCOPE), [])

    def test_versioned_record_missing_owner_fails_closed(self):
        invalid = dict(RECORD, schema_version="arre.record.v1", revision=1,
            scope_dimensions={"project": "demo"},
            retention={"policy": "explicit", "consent_recorded_at": STAMP},
            lifecycle="active", references=[], quality={})
        with self.assertRaisesRegex(RecallAdapterError, "owner"):
            restored_view([invalid], [], authorized_scope=SCOPE)

    def test_inputs_are_not_mutated(self):
        rows = [dict(RECORD)]
        restored_view(rows, [], authorized_scope=SCOPE)
        self.assertEqual(rows, [RECORD])


    def test_durable_journal_roundtrip_and_idempotence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "snapshot"
            root.mkdir()
            journal = Path(temp) / "authoritative" / "arre-tombstones.jsonl"
            tombstone = {"id": "r1", "scope": SCOPE, "at": STAMP}
            self.assertEqual(append_tombstone_journal(journal, tombstone, snapshot_root=root), tombstone)
            self.assertEqual(append_tombstone_journal(journal, tombstone, snapshot_root=root), tombstone)
            self.assertEqual(load_tombstone_journal(journal, snapshot_root=root), [tombstone])
            self.assertEqual(len(journal.read_text(encoding="utf-8").splitlines()), 1)

    def test_journal_is_rejected_inside_snapshot_rollback_domain(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "snapshot"
            root.mkdir()
            journal = root / "metadata" / "tombstones.jsonl"
            tombstone = {"id": "r1", "scope": SCOPE, "at": STAMP}
            with self.assertRaisesRegex(RecallAdapterError, "outside the snapshot"):
                append_tombstone_journal(journal, tombstone, snapshot_root=root)

    def test_corrupt_authoritative_journal_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "snapshot"
            root.mkdir()
            journal = Path(temp) / "authoritative" / "tombstones.jsonl"
            journal.parent.mkdir()
            journal.write_text("{broken\\n", encoding="utf-8")
            with self.assertRaisesRegex(RecallAdapterError, "corrupt authoritative"):
                load_tombstone_journal(journal, snapshot_root=root)

    def test_journal_rejects_cross_scope_duplicate_id(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "snapshot"
            root.mkdir()
            journal = Path(temp) / "authoritative" / "tombstones.jsonl"
            append_tombstone_journal(journal, {"id": "r1", "scope": SCOPE, "at": STAMP}, snapshot_root=root)
            with self.assertRaisesRegex(RecallAdapterError, "conflicting tombstone scope"):
                append_tombstone_journal(journal, {"id": "r1", "scope": "project:other", "at": STAMP}, snapshot_root=root)

    def test_concurrent_journal_appends_remain_complete_and_unique(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "snapshot"
            root.mkdir()
            journal = Path(temp) / "authoritative" / "tombstones.jsonl"
            tombstones = [
                {"id": f"r{index}", "scope": SCOPE, "at": STAMP}
                for index in range(24)
            ]
            with ThreadPoolExecutor(max_workers=8) as executor:
                results = list(executor.map(
                    lambda item: append_tombstone_journal(
                        journal, item, snapshot_root=root
                    ),
                    tombstones,
                ))
            self.assertEqual(len(results), len(tombstones))
            loaded = load_tombstone_journal(journal, snapshot_root=root)
            self.assertEqual({item["id"] for item in loaded},
                             {item["id"] for item in tombstones})
            self.assertEqual(len(journal.read_text(encoding="utf-8").splitlines()),
                             len(tombstones))

    def test_restore_can_consume_durable_journal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "snapshot"
            root.mkdir()
            journal = Path(temp) / "authoritative" / "tombstones.jsonl"
            append_tombstone_journal(journal, {"id": "r1", "scope": SCOPE, "at": STAMP}, snapshot_root=root)
            self.assertEqual(
                restored_view_from_journal(
                    [RECORD], journal, snapshot_root=root, authorized_scope=SCOPE
                ),
                [],
            )

if __name__ == "__main__":
    unittest.main()

