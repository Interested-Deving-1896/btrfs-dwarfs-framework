# BDFS Incus artifact interoperability

## Purpose

BDFS is the default integration and artifact-management layer for supported Incus container, Incus VM, QEMU disk-image and OCI import/export operations. It does not replace Incus, QEMU or OCI tooling. Format-specific upstream implementations remain adapters selected by explicit capability negotiation.

This contract complements:

- [BDFS Incus artifact intake](incus-artifact-intake.md) — read-only admission of IES Linux artifacts.
- [IncusOS integration](../integrations/incus-os/README.md) — existing IncusOS-specific workspace and DwarFS workflow.
- BDFS issues #105, #108 and #240.

## Ownership

| Concern | Owner |
|---|---|
| Artifact identity, manifests, digest, provenance, storage/catalogue, validation and conversion planning | BDFS |
| Incus image and instance import/export semantics | Incus adapter |
| VM disk inspection and format conversion | QEMU `qemu-img` adapter |
| OCI registry and image-layout transport | OCI tooling adapter (for example `skopeo`) |
| Cross-platform Incus lifecycle contracts and registry | Incus Engine Subsystem |
| Workflow/job orchestration and evidence collection | FSA |
| Managed guest lifecycle for KDE Neon Editions | KIM |

BDFS preserves the original input bytes as an immutable source artifact. Every conversion creates a separate derived artifact with its own digest, adapter identity/version, parent artifact reference, warnings and lossiness declaration. The original is never silently overwritten.

## Artifact classes are not interchangeable

- **Incus container:** a container image or root filesystem. It is not a VM disk.
- **Incus VM:** a VM image or bootable disk with declared bootability and relevant firmware/disk metadata. A rootfs directory or container tarball is insufficient.
- **OCI container:** an OCI image layout/archive or registry reference. OCI layers/configuration are not a QEMU virtual disk.
- **BDFS archive:** a BDFS storage/archival representation such as DwarFS. The DwarFS file itself is not automatically an Incus image or bootable VM disk.

The artifact schema enforces these class/format boundaries and requires explicit bootability metadata for VM artifacts.

## VMDK import and export

VMDK is a supported VM-disk interchange target in the artifact contract. BDFS must support both directions when the installed adapter and the specific VMDK variant are qualified:

- **Import:** accept a VMDK as an immutable source artifact, inspect its actual virtual-disk format and metadata, validate size/digest and supported subformat, then preserve the original bytes in BDFS. If normalization is requested, convert a staged copy into a separately identified BDFS-managed VM disk artifact and retain parent/child digests and conversion evidence.
- **Export:** select a verified BDFS VM disk artifact, stage an immutable/offline copy, convert that copy to VMDK with the declared QEMU adapter, inspect the result, verify its digest and metadata, and register it as a derived export artifact. Never convert a container rootfs or a DwarFS archive directly into VMDK and label it a VM.
- **Round-trip:** test import → BDFS-preserved source → normalized disk → VMDK export, and export → re-import, comparing disk content/geometry and boot qualification evidence where feasible. Byte-for-byte identity is not promised after conversion.
- **Capability negotiation:** declare VMDK import and VMDK export independently. Declare each conversion as an explicit directed edge with `inputFormat` and `outputFormat`; do not infer export support from import support or from the presence of the `.vmdk` extension.

VMDK is a disk format, not a complete VM definition. Preserve VM configuration separately, including firmware mode, virtual hardware compatibility, disk controller/bus, boot order and any required auxiliary disks. A single VMDK may be non-bootable or may represent only one disk in a multi-disk VM. The artifact may be called a bootable VM only after the disk and required VM metadata have passed the declared qualification checks.

QEMU VMDK support varies by installed QEMU version and VMDK subtype/features. The adapter must report the exact supported variants and options discovered from the installed tool; reject unsupported descriptors, extents, encryption, snapshots or other features rather than silently flattening or discarding them. Conversion operates only on an offline immutable source copy or a safe copy-on-write derivative, never on a disk attached to a running VM. Exported VMDK must be independently inspected after conversion.

The first implementation stage defines this contract and offline tests; it does not claim that a production VMDK adapter or every VMDK subtype is already implemented or qualified.

## Offline QEMU disk adapter

The first executable adapter is `scripts/bdfs-qemu-disk-adapter.py`. It wraps the installed `qemu-img` executable with argument arrays (never a shell command), inspects actual format metadata, calculates SHA-256 digests, and supports explicit conversion to `raw`, `qcow2` or `vmdk`. Optional VMDK subformats are allow-listed. It is intentionally an offline disk adapter, not an Incus lifecycle controller.

Examples:

```sh
python3 scripts/bdfs-qemu-disk-adapter.py inspect ./staged/source.vmdk
python3 scripts/bdfs-qemu-disk-adapter.py convert ./staged/source.qcow2 ./exports/disk.vmdk \
  --output-format vmdk --vmdk-subformat streamOptimized --source-is-offline
```

The explicit `--source-is-offline` flag is an operator assertion, not an automated proof that a disk is detached. The caller must stage a copy from a quiesced/offline source. The adapter refuses existing output paths, symlink inputs, encrypted images, backing-file images, internal snapshots, unknown formats, and VMDK descriptors with external or multiple extents (until bundle hashing/staging is implemented). It verifies that the source digest is unchanged, inspects the output format, and emits source/output digests and parent lineage. Failed partial output created by the adapter is removed. It does not infer bootability, preserve a complete VM definition, import into Incus, launch a guest or publish an artifact.

The test suite mocks `qemu-img`; it does not require QEMU, a real VMDK fixture, an Incus daemon or host privileges. Real-format qualification and VMDK subtype compatibility remain separate acceptance gates.

## BDFS VM-disk manifest bridge

`scripts/create-bdfs-vm-disk-manifest.py` converts a successful offline QEMU adapter report into a BDFS schema-v1 `vm-image` manifest. The shared BDFS artifact manifest schema admits `raw`, `qcow2` and `vmdk` disk payload formats. The bridge re-hashes the supplied payload, verifies its size and QEMU-reported format against the report, requires the expected adapter identity/version, validates the result against the canonical manifest schema, and creates a new manifest file without overwriting an existing file.

The generated manifest records the parent SHA-256 and adapter version. It deliberately marks conversion as lossy, records omitted VM metadata, and leaves bootability unqualified and security review required. A disk image can contain credentials or machine identity; the bridge therefore does not assert `containsSecrets=false` or `containsMachineIdentity=false`. It does not move the payload into BDFS storage, commit a catalogue entry, scan the disk, import into Incus or publish anything. This is a manifest-generation bridge only; storage/catalogue integration and security qualification remain separate gates.

Example:

```sh
python3 scripts/create-bdfs-vm-disk-manifest.py conversion-report.json \
  --payload ./exports/disk.vmdk --output ./exports/disk.vmdk.manifest.json
```

## Local content-addressed storage adapter

`scripts/commit-bdfs-artifact.py` is an explicit local filesystem CAS backend for a validated BDFS artifact manifest and matching payload. It stores immutable objects under `objects/sha256/<prefix>/<digest>` and a manifest under `manifests/<artifactId>.json`. It verifies the payload digest and size before staging, writes through a same-filesystem temporary file, uses exclusive object/manifest creation, marks objects and manifests read-only, verifies pre-existing objects, and treats an identical repeat commit as idempotent. The store root is always supplied explicitly; there is no default or production path.

Example:

```sh
python3 scripts/commit-bdfs-artifact.py ./exports/disk.vmdk.manifest.json \
  --payload ./exports/disk.vmdk --store ./bdfs-artifact-store
```

This is a local CAS backend prototype, not yet integrated with BDFS's Btrfs/DwarFS volume lifecycle, daemon, retention policy, garbage collection, quota controls, or transactional catalogue service. A committed disk still requires security scanning and VM boot qualification before it may be imported or published. No Incus operation is performed.

## Default import flow

1. Discover the input and identify its declared class/format; never infer support from its filename alone.
2. Inspect without executing guest code, OCI entrypoints, hooks or maintainer scripts.
3. Validate the artifact manifest, source identity, immutable revision where applicable, digest, size, architecture and security policy.
4. Preserve the exact original payload in BDFS storage.
5. Resolve an adapter capability manifest for the requested import operation.
6. Produce a deterministic plan. Reject missing, unavailable or semantically incompatible conversion edges.
7. Convert into a new staged output only when the adapter explicitly declares that edge.
8. Verify output digest and metadata, then commit the derived artifact and lineage record to BDFS.
9. Keep Incus import, instance creation, OCI push and publication as separately authorized operations.

## Default export flow

1. Select an immutable BDFS artifact and verify its manifest and payload digest.
2. Select the requested target class/format and inspect adapter capabilities.
3. Plan the exact export path, including architecture, firmware, disk bus, OCI platform and any lossiness.
4. Run the selected upstream adapter against a staged copy or immutable source.
5. Verify the output and write a new export manifest with digest, provenance and adapter evidence.
6. Publish or import into Incus only through a separate, explicitly authorized operation.

## Adapter families

| Adapter | Intended responsibility | Important boundary |
|---|---|---|
| Incus native | Import/export Incus container and VM images using Incus-native image representations | Keep Incus image semantics; use VM-specific image export where required |
| Incus migration | Intake supported disk/rootfs inputs through `incus-migrate` | VM inputs must be bootable; container inputs must provide a root filesystem |
| QEMU | Inspect and convert supported disk formats using `qemu-img` | Never modify an image in use by a VM; use a verified offline copy; VMDK subtype support is version-dependent |
| OCI | Inspect/copy OCI layouts, archives and registry references using compatible OCI tools | Keep OCI image config/layers separate from VM disk formats |
| Legacy IncusOS | Preserve the existing IncusOS workspace and DwarFS archive behavior | Its current DwarFS-to-tar import path is container-style and does not implement VM disk conversion |

The adapter capability schema records each direction independently. An adapter that can import a format is not assumed to be able to export it. Conversion operations must declare both input and output formats. Only installed, version-checked and explicitly declared capabilities may be planned.

## Conversion graph policy

Conversion is a directed graph of declared edges, not a universal format converter. Every edge must identify:

- input and output artifact class/format;
- adapter ID and version;
- direction and availability;
- architecture and firmware constraints;
- required tools/capabilities and privilege level;
- whether conversion is lossy, plus warnings;
- verification evidence.

No automatic conversion is permitted between container and VM classes, OCI and VM disks, or other semantically incompatible classes. A future explicit rootfs-to-OCI builder may be added as its own edge; it must not be inferred from a tarball. VM-to-container extraction, where ever supported, must also be a separately named and reviewed operation.

## Safety defaults

- Inspection and planning are read-only.
- No implicit Incus remote, project, profile, storage pool, endpoint or credential selection; no fallback to a default/production remote.
- No guest launch, import, export, push, publication, update or host mutation in contract CI.
- QEMU conversion must operate on an offline immutable copy or a safe copy-on-write derivative, never a disk in active use.
- Preserve originals and stage outputs separately; verify before accepting a derivative.
- Reject path traversal, unsafe links, malformed archives, digest mismatches and unbounded resource claims.
- Never execute OCI entrypoints, hooks, guest code or package maintainer scripts during inspection.
- Credentials are supplied through an external secret boundary and never enter manifests, logs or artifacts.
- Report `invalid`, `unsupported`, `adapter-unavailable`, `conversion-failed` and `verified` as distinct outcomes.

## Current implementation status

The existing IncusOS script supports a narrow DwarFS archive workflow. Its current `--type vm` option does not create a bootable VM disk; the import path builds a container-style tarball and currently derives architecture from the executing host. It must not be treated as the shared VM adapter.

The verified offline intake gate in PR #235 only returns an eligibility report. It does not import, launch or publish an Incus artifact. This contract is the next layer: schema and adapter capability declarations first, followed by offline validation/planning, then independently gated adapters.

No live Incus, QEMU conversion, OCI registry write, guest launch or host qualification is claimed until exact-head tests and disposable integration tests provide evidence.
