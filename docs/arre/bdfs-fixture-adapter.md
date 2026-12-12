# BDFS ARRE fixture adapter

The prototype in `integrations/arre/bdfs_adapter.py` is a **read-only restore
filter**, not a production storage backend. It demonstrates one critical
invariant: a BTRFS/DwarFS snapshot rollback must not resurrect a record whose
forget tombstone exists in the authoritative journal outside that snapshot.

The adapter exposes `restored_view_from_journal()` as the single-call fixture gate: it loads the authoritative journal under a shared lock, then filters records recovered from a snapshot before returning the view. The lower-level adapter also receives records recovered from a snapshot and authoritative tombstones. It validates tombstone IDs, scopes and timestamps, filters to one exact authorized scope, and removes forgotten IDs before returning a deterministic view. A POSIX local journal primitive appends and loads JSONL tombstones with exclusive writer/shared reader sidecar locks, complete-write handling, fsync, and path validation that rejects locations inside the supplied snapshot rollback root. Concurrent append tests verify unique, complete records. This primitive is not yet wired to BDFS snapshot/restore orchestration and does not mount filesystems, invoke BTRFS/DwarFS commands, delete data, or modify a snapshot.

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

The journal helper is a local durability building block, not proof that the configured path is on independent durable storage: deployments must ensure its backing device, mount, backup and failure domain are outside the snapshot rollback domain. It uses POSIX file locking and fsync, but does not provide replicated quorum, encryption, remote acknowledgements, physical erasure or BDFS lifecycle integration. This adapter does not claim end-to-end BDFS storage integration. A production backend still needs acceptance of the draft [UAAPI ARRE v1 consumer contract](https://github.com/Interested-Deving-1896/unified-agnostic-api/blob/feat/agnostic-recall-remembrance-engine/docs/arre-v1-consumer-contract.md), a durable journal outside the snapshot rollback domain, atomicity/integrity guarantees, restore orchestration and filesystem-specific integration tests. The contract proposal defines tombstone propagation semantics; this adapter does not yet implement them.


## Versioned record handling

The fixture adapter also recognizes UAAPI `arre.record.v1` records. For in-scope records it validates the revision, owner, typed scope dimensions, retention consent metadata and lifecycle state; non-active records are not exposed. It remains a deliberately narrow restore-view check, not a replacement for the full UAAPI schema validator or a durable tombstone journal.
