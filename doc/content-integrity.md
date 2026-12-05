# BDFS content-integrity digest contract

BDFS directory-tree inventories retain the existing streaming SHA-256
implementation and its file-descriptor safety checks: open without following
symlinks where supported, verify the opened inode/type against the directory
entry observation, and hash in bounded 1 MiB reads. This change adds a typed
UAAPI-compatible content-integrity record to regular-file entries while
preserving the existing `sha256` field for older consumers.

Each new file entry includes `content_digest` with schema version, algorithm,
encoding, scope, canonicalization version, relative-path subject, lowercase
SHA-256 value, and byte size. The value and size must agree with the existing
`sha256` and `size` fields. The manifest schema references the shared
UAAPI-compatible schema under `schemas/uaapi/`.

The BDFS tree diff planner accepts legacy manifests without `content_digest`
for compatibility. When typed metadata is present, it validates the record
against the file path, byte count, and legacy digest and rejects mismatches.
It does not infer a missing record or silently relabel legacy evidence.

A matching digest establishes byte equality for the exact file bytes and
scope only. It does not establish authenticity, provenance, source identity,
ownership, authorization, or trust. Git commit IDs, BDFS object identities,
and provider-native identifiers remain separate. The inventory never follows
symlinks and this contract does not authorize materialization, restore, or
namespace activation.

The reusable contract is proposed in
[UAAPI PR #29](https://github.com/Interested-Deving-1896/unified-agnostic-api/pull/29);
this BDFS schema copy is a consumer integration pending review-based upstream
acceptance and version pinning.
