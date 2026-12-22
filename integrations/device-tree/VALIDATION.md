# Validation and promotion gates

The inventory and matrix are planning records, not evidence of compatibility.
No upstream source has been approved or pinned yet. The example board is illustrative.

## Source inventory
Before building, record the upstream URL, immutable commit, source path, license
and license-file location, content digest, and board/kernel compatibility evidence.
Review license obligations before redistribution. Do not treat a branch name or
an example manifest as a reproducible source pin.

## Compatibility matrix
Record the exact board revision, architecture, kernel revision, bootloader revision,
binding revision, source digest, and evidence for each validation level. Unknown
values remain null; never infer compatibility from architecture alone.

## Proposed progression
1. Validate the manifest and published schema offline.
2. Pin and review source and license inventory.
3. Compile synthetic DTS/overlay fixtures in an isolated, versioned toolchain.
4. Validate real sources against the selected kernel bindings and record results.
5. Compare repeat builds and record artifact digests and provenance.
6. Integrate with BDFS kernel, boot and image planning only after target checks.
7. Perform board testing and any boot-media writes only with separate authorization.

These gates are proposed, not implemented hardware or build validation. Independent
review remains required before merging; no live device operation is authorized.
