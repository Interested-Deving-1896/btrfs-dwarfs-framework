# Penguins-eggs integrations adapter for BDFS

## Status

Architecture registration plus an initial offline contract fixture. This directory does not contain an executable adapter. The catalogue snapshot schema defines a caller-supplied metadata envelope; it is not a claim that the upstream catalogue currently publishes this schema or machine-readable manifests.

## Upstream integration contract

- Canonical adapter catalogue: https://github.com/Interested-Deving-1896/penguins-eggs-integrations
- First-party consumers/generations: https://github.com/Interested-Deving-1896/penguins-eggs and https://github.com/Interested-Deving-1896/oa-tools
- BDFS host: https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework
- GME coordination: https://github.com/Interested-Deving-1896/penguins-eggs/issues/27

## Initial metadata-only contract

The proposed BDFS-side snapshot contract is defined in [the JSON Schema](../../schemas/penguins-eggs-integrations-catalogue-snapshot.schema.json), with synthetic regression fixtures in [test_penguins_eggs_catalogue_snapshot.py](../../tests/python/test_penguins_eggs_catalogue_snapshot.py).

- Bind every snapshot to the canonical catalogue repository and a full immutable 40-character commit SHA.
- Describe entries using stable IDs, category, relative source path, declared capabilities, requested permission labels, and an explicit compatibility result.
- Reject absolute/traversing/backslash paths, unknown fields, unknown permission labels, mutable catalogue refs, and any assessment state other than `unverified`.
- Require `execution_policy: metadata-only`; descriptor contents are data, never commands or import targets.
- Keep unsupported or unverified compatibility distinct from a positive capability qualification.

The tests use synthetic data only. They do not fetch the catalogue, inspect upstream plugin source, execute plugins, establish compatibility, or authenticate provenance. The schema is a BDFS proposal and must not be represented as an upstream-published manifest contract.

## Intended responsibilities

1. Discover pinned integration manifests and report versions, capabilities, declared dependencies, compatibility ranges, and permissions without loading or executing plugin code.
2. Validate that a selected adapter is compatible with the BDFS host, supported distro/architecture, and requested operation.
3. Produce a deterministic dry-run plan and evidence report before any workspace, snapshot, image, or filesystem operation.
4. Where a future adapter explicitly supports it, map Penguins-eggs build outputs and workspace artifacts to BDFS-managed workspaces, Btrfs snapshots, or DwarFS images.
5. Preserve source commit, integration revision, artifact checksums, generation, and transformation provenance.

## Non-goals and safety boundaries

- Do not copy the Penguins-eggs integrations implementation into BDFS or create a competing plugin registry.
- Do not execute arbitrary integration scripts during discovery or validation.
- Do not modify live root filesystems, partitions, mount tables, bootloader state, snapshots, or image stores by default.
- No automatic deletion, rollback, package publishing, signing, deployment, or remote publication.
- All mutating operations must be opt-in, dry-run capable, least-privilege, and protected by explicit confirmation and recovery guidance.
- Pin the integrations repository to an immutable commit or signed release; never follow a floating branch for production execution.

## Implementation sequence

- [x] Define an initial BDFS-owned metadata-only catalogue snapshot schema and synthetic negative/positive fixtures.
- [ ] Confirm a stable upstream manifest contract with the catalogue maintainers; do not infer one from source-directory layout.
- [ ] Implement read-only discovery and compatibility reporting.
- [ ] Add deterministic dry-run planning and authenticated provenance records.
- [ ] Pilot a non-destructive export/import workflow against disposable test workspaces.
- [ ] Add Btrfs snapshot and DwarFS workflows only after isolated tests and explicit operation authorization.
- [ ] Document supported core generations, adapter versions, distributions, architectures, and limitations.

## Acceptance criteria

- Clean-checkout tests pass without requiring a live Btrfs filesystem.
- Discovery cannot execute plugin code or invoke privileged commands.
- Unsupported capabilities are reported explicitly.
- Plans are deterministic and include exact pinned revisions and artifact provenance.
- Destructive operations are absent from the initial implementation and remain disabled by default.
