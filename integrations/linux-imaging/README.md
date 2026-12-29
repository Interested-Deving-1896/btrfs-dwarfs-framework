# Linux Imaging Engine

**Status: architecture and contract foundation.** This directory does not yet implement image production, remastering, booting, deployment, or publication.

The Linux Imaging Engine is the BDFS subsystem for coordinating Linux system-image workflows across interchangeable imaging backends. **Penguins-Eggs-Suite is the intended authoritative core/control plane**: it owns the generation-neutral orchestration model and delegates product-specific work to separately versioned backends. BDFS is a storage, integrity, snapshot, and artifact-preservation provider—not a second remaster engine.

## Repository and ownership model

| Component | Ownership |
|---|---|
| BDFS `integrations/linux-imaging/` | Host-side integration contract, capability evidence, BDFS storage adapters, and safety boundary |
| [Penguins-Eggs-Suite](https://github.com/Interested-Deving-1896/Penguins-Eggs-Suite) | Intended core/control plane, job model, orchestration, backend selection, and unified operator interface |
| [penguins-eggs](https://github.com/Interested-Deving-1896/penguins-eggs) | Legacy backend source (All-features lineage), subject to compatibility audit |
| [oa-tools](https://github.com/Interested-Deving-1896/oa-tools) | Candidate next-generation backend lineage; its future naming/role must be reconciled before activation |
| `penguins-eggs-legacy` | Proposed downstream compatibility identity for the legacy generation; it currently maps to the existing `penguins-eggs` source repository and is not a repository rename |
| GUI projects | Optional CLI/TUI/GUI clients; they consume the suite's stable interface and do not own imaging lifecycle policy |

The Suite's existing generation model uses the explicit backend IDs `next` (the `oa-tools` source lineage) and `legacy` (the `penguins-eggs` All-features lineage). The Linux Imaging Engine must preserve those identities and must not invent a default or silently fall back. The table records intended roles, not a claim that either backend already implements every imaging capability.

## Responsibility boundaries

### Penguins-Eggs-Suite core

- Define a stable, generation-neutral imaging job and artifact model.
- Discover registered backends without executing backend code.
- Validate pinned backend identity, declared capabilities, compatibility, and required inputs.
- Produce deterministic plans and explain unsupported or unqualified operations.
- Coordinate CLI/TUI/GUI clients through one versioned interface.
- Preserve provenance across source, transformation, and output artifacts.
- Require explicit authorization for every mutating or privileged stage.

### Imaging backends

- Implement only the capabilities they explicitly declare and qualify.
- Own their native image composition/remaster implementation and product-specific validation.
- Report exact backend version/revision and toolchain requirements.
- Never gain implicit authority to publish, sign, boot, install, deploy, or mutate a host.

### BDFS

- Provide verified artifact storage and, after a separately authorized operation, workspace/snapshot/archive integration.
- Use BTRFS for copy-on-write workspace/snapshot capabilities and DwarFS for compressed archival where supported.
- Record SHA-256 digests, source revision, backend revision, artifact format, and transformation provenance.
- Keep source artifacts intact; stage copies into caller-selected destinations.
- Never execute an Eggs build/remaster command as a side effect of discovery or validation.

## Initial execution policy

The first implementation milestone is **offline, deterministic, plan-only**:

- No backend code loading or execution during discovery.
- No package-manager invocation or privileged setup.
- No filesystem writes, mount/unmount, partition changes, bootloader changes, signing, deployment, or publication.
- No workflow dispatch, remote registry access, or mirror writes.
- No implicit paths, credentials, or default output destinations.
- Mutating operations remain unavailable until their own implementation, tests, recovery design, and authorization gate are reviewed.

The BDFS request schema at `schemas/bdfs/linux-imaging-job.schema.json` and artifact record schema at `schemas/bdfs/linux-imaging-artifact.schema.json` deliberately fixes `execution_mode` to `plan-only` and `mutations_authorized` to `false`. This matches the Suite planner's current `dry_run: true` and `execution_allowed: false` boundary. These are declarative contracts, not execution capability grants. Artifact records require SHA-256, immutable/read-only semantics, explicit source generation and revision provenance, and evidence-bearing validation status.

## Offline Suite metadata bridge

`scripts/linux_imaging_plan.py` reconciles a BDFS job with caller-supplied JSON snapshots from the Suite `MetadataOnlyBackendAdapter.describe()` and `.capabilities()` methods. Example:

```sh
python3 scripts/linux_imaging_plan.py --job job.json --suite-description suite-description.json --suite-capabilities suite-capabilities.json
```

The bridge checks the explicit backend ID, immutable revision, generation, source-repository identity, and metadata-only/no-execution flags. It follows the Suite v1 capability contract: inventory states are `unverified` or `reviewed`, and individual capability states are `supported`, `partial`, `unsupported`, or `unverified`. A requested capability qualifies for a `plan-only` result only when the inventory is reviewed and that capability is explicitly `supported` with evidence tied to the exact pinned source revision. The Suite's current unverified, empty inventories therefore produce `blocked`; malformed, duplicate, stale-evidence, or identity-mismatched snapshots are rejected. The bridge consumes supplied snapshots only: it does not import the Suite, contact GitHub, discover backends, inspect the host, or spawn backend processes. The fixtures are contract evidence, not live Suite runtime evidence. The bridge checks snapshot shape, identity, revision consistency, capability status, and the presence of evidence references; it does **not** authenticate who produced or reviewed a snapshot, fetch or validate the referenced evidence, or independently establish that a capability is supported. Treat snapshots marked `reviewed` as trusted review inputs supplied by the caller. Even a `plan-only` result never authorizes or enables runtime execution.


## Read-only artifact integrity verification

`scripts/linux_imaging_artifact_verify.py` verifies an existing artifact record against the bytes at its explicit path. Example:

```sh
python3 scripts/linux_imaging_artifact_verify.py --record artifact-record.json
```

The verifier validates the record against `schemas/bdfs/linux-imaging-artifact.schema.json`, requires a canonical absolute path to a regular non-symlink file, opens it read-only, streams SHA-256, and checks the recorded byte size and digest. It rejects a file that changes while being read. It emits a verification result only; it does not create or update records, copy artifacts, change permissions, mount filesystems, or invoke a backend. A successful digest check establishes byte integrity against the supplied record, not image bootability, authenticity, safety, or backend qualification. The test suite uses synthetic fixture bytes only.
The successful JSON result has a strict, stable shape: `result` (`verified`),
`artifact_id`, `path`, `size_bytes`, `sha256`, `read_only: true`, and
`writes_performed: false`. Fixture tests lock the exact field set and bind each
reported value to the supplied record and bytes. Penguins-Eggs-Suite's
metadata-only consumer can compare a caller-supplied result against its artifact
record to detect handoff mismatches; that comparison is not an authenticated
attestation and must not be treated as proof that BDFS actually ran.


## Planned lifecycle

1. **Discover** explicitly supplied source roots and registered backend descriptors (read-only).
2. **Inspect** file type, size, digest, and declared provenance without booting or executing the image.
3. **Plan** a selected backend operation against an explicit target profile and destination.
4. **Compose/customize** through a separately qualified backend (not implemented by this foundation).
5. **Validate** the output using backend-specific checks plus independent artifact integrity checks.
6. **Stage/preserve** a copy through BDFS after explicit confirmation; never move or delete the source.
7. **Snapshot/archive** through BTRFS/DwarFS only after a separate confirmation and verified BDFS API mapping.
8. **Export/import/restore/deploy** only through separately reviewed capability adapters and explicit operation authorization.

A job may stop at any stage. A plan or successful artifact validation does not imply that an image is bootable, installable, secure, or suitable for deployment.

## Capability and qualification states

Backend declarations and operation results must distinguish:

- `declared`: advertised by a pinned descriptor, not yet tested.
- `implemented`: code exists, but qualification evidence may be incomplete.
- `tested`: automated tests passed for the stated fixture/environment.
- `qualified`: the project has recorded the required environment-specific evidence.
- `unsupported`: the backend explicitly does not provide the capability.
- `blocked`: required evidence, dependency, or authorization is missing.

Detection is not qualification. Unknown values stay unknown; the engine must not infer support from a repository name or file extension.

## Compatibility and target dimensions

The design is distro- and architecture-agnostic. Compatibility must be explicit across at least:

- distribution and release;
- CPU architecture and ABI;
- image format and boot mode;
- init system and package-management assumptions;
- firmware mode and bootloader expectations;
- backend revision and toolchain versions.

No distribution/architecture combination is certified by this architecture document alone.

## Existing BDFS Penguins-Eggs work

This engine is the higher-level orchestration layer. It must coexist with, not replace or silently absorb, the existing draft contracts:

- [Penguins-Eggs artifact boundary PR #267](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/pull/267) — artifact preservation and BDFS ownership.
- [Penguins-eggs integrations adapter PR #215](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/pull/215) — read-only adapter discovery and compatibility boundary.

Those BDFS follow-up PRs remain open/draft and are not assumed merged or available on `main`: [BDFS PR #267](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/pull/267) defines the artifact-preservation boundary, and [BDFS PR #215](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/pull/215) covers metadata-only integration discovery.

The Suite control-plane foundation is now present on Suite `main`. [Suite PR #1](https://github.com/Interested-Deving-1896/Penguins-Eggs-Suite/pull/1) (the monorepo/control-plane foundation), [PR #3](https://github.com/Interested-Deving-1896/Penguins-Eggs-Suite/pull/3) (adapter snapshot isolation), and [PR #9](https://github.com/Interested-Deving-1896/Penguins-Eggs-Suite/pull/9) (the clean consolidation carrying fake-backend orchestration, deterministic metadata-only planning, strict plan-envelope validation, and regression coverage) have all been merged into Suite `main`. PR #9's exact-head registry/identity workflow [run #102](https://github.com/Interested-Deving-1896/Penguins-Eggs-Suite/actions/runs/52219422908) passed before merge. This establishes the tested control-plane foundation only: its orchestration tests use fake adapters, and the real `oa-tools` and legacy `penguins-eggs` runtime adapters remain unimplemented/unqualified.

The historical Suite PR #4 implementation was integrated into the consolidated PR #9 change set; PR #4 is not a separate integration prerequisite. This BDFS contract consumes the Suite architecture rather than creating a competing registry or orchestration engine. Reconcile the remaining open BDFS follow-ups with the current Suite contracts before promoting overlapping interfaces.

## Acceptance criteria for the next implementation stages

- A versioned suite API and backend descriptor are agreed before backend execution.
- Backend selection is pinned to immutable revisions; floating branches are not production inputs.
- Synthetic fixtures cover valid, malformed, unsupported, conflicting, and hostile descriptors.
- Discovery and planning are deterministic and side-effect-free.
- Tests run without a live BTRFS filesystem, real ISO, privileged process, or network.
- Artifact staging verifies SHA-256 before and after copy and preserves the source.
- Every future mutating capability has its own dry-run, confirmation, failure, and recovery tests.
- No release, deployment, publication, mirror propagation, or production activation is implied by this foundation.

## References

- [Penguins-Eggs-Suite](https://github.com/Interested-Deving-1896/Penguins-Eggs-Suite)
- [BDFS architecture](../../doc/architecture.md)
- [BDFS Penguins-Eggs artifact integration](../penguins-eggs/README.md) (draft PR #267)
- [BDFS Penguins-eggs integrations adapter](../penguins-eggs-integrations/README.md) (draft PR #215)

## Fixture-backed artifact staging primitive

`scripts/linux_imaging_stage.py` implements the first copy-preserving BDFS
staging primitive; its contract and CLI are documented in
[`STAGING.md`](STAGING.md). Dry-run is the default. An explicit
`--confirm-copy` is required to create a new destination, and the tool
validates source SHA-256/size before and after the copy, verifies the
destination independently, rejects symlinked path components, and refuses
to overwrite an existing destination. Tests use synthetic bytes and temporary
directories only.

This is a local file-copy primitive, not a live Suite-to-BDFS network adapter
or authenticated Suite integration. It consumes caller-supplied digest and
size metadata; it does not authenticate the artifact record or provenance.
It does not invoke a backend, create an image, create BDFS workspaces or
snapshots, or authorize any live operation. No real artifact has been staged
as part of this change.
