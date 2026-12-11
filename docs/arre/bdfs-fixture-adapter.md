# BDFS ARRE fixture adapter

The prototype in `integrations/arre/bdfs_adapter.py` is a **read-only restore
filter**, not a production storage backend. It demonstrates one critical
invariant: a BTRFS/DwarFS snapshot rollback must not resurrect a record whose
forget tombstone exists in the authoritative journal outside that snapshot.

The adapter receives two fixture inputs: records recovered from a snapshot and
authoritative tombstones. It validates tombstone IDs, scopes and timestamps,
filters to one exact authorized scope, and removes forgotten IDs before
returning a deterministic view. It never mounts filesystems, invokes BDFS/BTRFS
commands, writes a journal, deletes data, or modifies a snapshot.

## Lifecycle boundary

- Snapshot records are rollbackable data.
- Forget tombstones are authoritative deletion metadata and must be stored
  outside the rollback domain by a future BDFS backend.
- Restore and index rebuild must apply the authoritative tombstone set before
  exposing records.
- A malformed tombstone or conflicting duplicate ID fails closed.
- Physical erasure from immutable/compressed archives and replicas is not
  guaranteed by this prototype and must be reported by a future backend.

## Verification

Run `python3 -m unittest discover -s tests/arre -p 'test_*.py' -v`.

This fixture adapter does not claim end-to-end BDFS storage integration. A
production backend still needs acceptance of the draft [UAAPI ARRE v1 consumer contract](https://github.com/Interested-Deving-1896/unified-agnostic-api/blob/feat/agnostic-recall-remembrance-engine/docs/arre-v1-consumer-contract.md), a durable journal outside the snapshot rollback domain, atomicity/integrity guarantees, restore orchestration and filesystem-specific integration tests. The contract proposal defines tombstone propagation semantics; this adapter does not yet implement them.


## Versioned record handling

The fixture adapter also recognizes UAAPI `arre.record.v1` records. For in-scope records it validates the revision, owner, typed scope dimensions, retention consent metadata and lifecycle state; non-active records are not exposed. It remains a deliberately narrow restore-view check, not a replacement for the full UAAPI schema validator or a durable tombstone journal.
