# BDFS Home & Storage Metadata Scrubber Engine

Status: **offline contract and deterministic planner prototype**  
Issue: [#268](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/268)

## Purpose

The engine joins BDFS's home-directory lifecycle to its scheduled Btrfs integrity scrub and introduces a common evidence model for home roots, subvolumes, mounts, partitions, devices and files. It is not a single destructive "clean everything" command.

The initial implementation is intentionally offline: it accepts a caller-supplied inventory, validates scope, and produces a deterministic plan. It does not enumerate the host, run `btrfs`, call ExifTool, open block devices, or modify any file.

## Four separate metadata/integrity domains

| Domain | What it means | Examples | Initial behavior |
|---|---|---|---|
| Filesystem integrity | Validate stored data/metadata checksums and use filesystem-supported redundancy for repair | Btrfs scrub status, read/checksum errors, corrected/uncorrectable counters | Plan/report only; invoking repair remains separately authorized |
| Filesystem metadata | Audit inode and namespace attributes | owner/group, mode, ACL, xattrs, capabilities, SELinux labels, flags, timestamps, hardlinks, sparse/reflink state | Read-only inventory; never normalize by default |
| File-content metadata | Inspect/remove embedded metadata inside file formats | EXIF, GPS, XMP, IPTC, PDF/Office properties, audio/video tags | Adapter-based; separate staged output plus read-back verification required |
| Storage/device metadata | Inspect storage topology and on-disk structures | partition table, filesystem UUID/label, superblock identity, device health | Read-only inspection only; no format/wipe/secure erase/repartition |

A Btrfs scrub is an integrity operation, not a privacy metadata remover. Removing EXIF from a photo does not verify Btrfs checksums. These operations must have separate result statuses and evidence.

## Relationship to existing BDFS features

- `bdfs home` remains the home/snapshot interface and recovery-point provider.
- `configs/bdfs-scrub.sh` remains the current Btrfs mount scrub entry point until a compatible adapter is implemented and tested.
- `bdfs-scrub.service` and `bdfs-scrub.timer` remain the systemd scheduling layer; the engine should consume/report their results rather than create a parallel scheduler.
- BDFS partition/device and artifact manifests remain authoritative for their respective identities. This engine must not create another device registry or artifact store.

## Intended lifecycle

1. **Discover** — read-only home, mount, subvolume and device discovery through explicit adapters.
2. **Inventory** — capture metadata coverage and immutable source identities.
3. **Plan** — produce a canonical plan bound to SHA-256 of the inventory and policy.
4. **Authorize** — evaluate the existing BDFS/FSA authorization boundary for any operation that writes.
5. **Execute** — invoke only a qualified adapter for the exact approved scope.
6. **Verify** — read back the result and compare expected metadata/content/integrity evidence.
7. **Reconcile** — report completed, failed, unsupported, skipped and drift-invalidated work.

The current planner implements offline validation/planning, drift detection and deterministic reconciliation of caller-supplied adapter evidence. `build_result()` verifies the plan digest, validates evidence identifiers/statuses/digests, and refuses to report unsupported or unknown evidence as a full pass. It deliberately has no execution adapter and does not collect evidence itself.

## Scope and path rules

- The selected root must be an absolute normalized POSIX path.
- Every inventory entry must remain beneath that root.
- Dot components, duplicate IDs/paths, symlink resolution and undeclared mount-boundary crossings are rejected.
- The baseline never follows symlinks. A future adapter may add a separately versioned, explicit symlink policy.
- Mounts are not recursively traversed unless their identity is declared in the scope manifest.
- Inventory limits are bounded; the v1 planner caps entries at 100,000 and paths at 4,096 characters.

## Evidence model

Each inventory/plan/result should retain:
- schema and engine versions;
- selected scope and adapter identities/versions;
- source inventory SHA-256 and canonical plan SHA-256;
- filesystem UUID/subvolume/device identity when available;
- per-entry metadata coverage and explicit unsupported/unknown states;
- requested operation, authorization reference, adapter exit/result and timestamps;
- before/after digests and read-back verification;
- warnings, fidelity losses, skipped items and drift invalidation.

The prototype's plan hash is deterministic for identical JSON input. Any inventory change changes its source digest and requires replanning.

## Upstream candidate assessment

- **Bleach**: broad offline file-content metadata coverage (images, PDFs, video/audio, RAW, DOCX and text) and describes non-destructive/backup defaults. Evaluate as a possible format adapter, not as a filesystem scrubber.
- **MetadataScrubber**: photo-focused, local-first implementation with metadata read-back, lossless metadata-only path and explicit unsupported/unknown byte reporting. Its strongest contribution is the verify-after-write design; it is not a partition or inode metadata scrubber.
- **Metadata_Scrubber**: ExifTool/n8n/Docker analyzer/scrubber workflow. HTTP/webhook and container orchestration are not suitable as a required local BDFS dependency; assess only the ExifTool processing concepts and do not enable a network service in the local scrub path.
- **metadata-scrubber-tool**: CLI offers read, dry-run, batch processing and before/after verification for images, PDF and Office files. Candidate adapter only after license, dependency and fidelity audit.
- **meta-scrubber**: streaming metadata remover, explicitly describes itself as work-in-progress with limited format support and no guarantees; not suitable as a trusted default.
- **n2h.metadata_scrubber** and **FreeScrub**: repository identity/source availability and actual implementation/license require further verification before any reuse. No code is copied from these projects in this prototype.

No upstream implementation is copied or vendored in this stage. Pin exact commits, record licenses and run adapter-specific security/fidelity tests before selecting any dependency.

## Current files

- `tools/home_storage_scrubber/planner.py` — deterministic, side-effect-free planner.
- `schemas/home-storage-scrubber-inventory.schema.json` — v1 inventory contract.
- `schemas/home-storage-scrubber-plan.schema.json` — v1 deterministic plan contract.
- `schemas/home-storage-scrubber-result.schema.json` — v1 result and adapter-evidence contract.
- `tests/fixtures/home-storage-scrubber/inventory-v1.json` and `result-v1.json` — representative input/evidence fixtures.
- `tests/test_home_storage_scrubber_planner.py` — offline boundary and drift tests.

## Run the prototype tests

```sh
python3 -m unittest discover -s tests -p 'test_home_storage_scrubber_planner.py' -v
python3 -m json.tool schemas/home-storage-scrubber-inventory.schema.json >/dev/null
for schema in schemas/home-storage-scrubber-*.schema.json; do python3 -m json.tool "$schema" >/dev/null; done
for fixture in tests/fixtures/home-storage-scrubber/*.json; do python3 -m json.tool "$fixture" >/dev/null; done
```

## Not enabled

No live filesystem scrub, repair, snapshot creation/deletion, home conversion, file replacement, xattr/ACL normalization, mount operation, partition write, format, wipe, discard, secure erase, device firmware operation, external upload, service activation, or mirror propagation is implemented or authorized by this prototype.
