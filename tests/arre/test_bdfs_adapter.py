import unittest
from integrations.arre.bdfs_adapter import RecallAdapterError, restored_view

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


if __name__ == "__main__":
    unittest.main()

