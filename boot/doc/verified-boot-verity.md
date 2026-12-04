# Verified Boot and dm-verity Integration Architecture

**Status:** architecture and source-inventory proposal; not a production boot implementation.

This document defines how BDFS should integrate verified-boot, dm-verity, AVB/FEC,
initramfs, image-construction, and verification projects. It deliberately separates
trusted boot-path components from build-time tools, test fixtures, research code,
and projects that must not be used to weaken verification.

## Goals

- Make BDFS the common orchestration and policy layer for verified immutable roots.
- Keep the boot trust chain explicit: firmware/bootloader -> authenticated kernel
  and initramfs -> authenticated root-hash metadata -> dm-verity mapping -> read-only
  root image -> controlled handoff to the real root.
- Support a DwarFS-backed immutable root without assuming that DwarFS itself is a
  block filesystem or that dm-verity automatically verifies a mounted DwarFS tree.
- Preserve Btrfs for mutable state, snapshots, rollback metadata, and writable data.
- Reuse upstream implementations through pinned, auditable adapters rather than
  copying entire repositories into `boot/`.
- Preserve platform-specific formats. ChromiumOS vboot/GPT kernel attributes,
  ChromeOS dm-verity metadata, Android AVB, UEFI Secure Boot, and generic Linux
  initramfs flows are distinct profiles, not interchangeable switches.

## Non-negotiable security invariants

1. **No verification bypass.** No boot profile may disable dm-verity, AVB, signature
   checking, Secure Boot, or encryption as a convenience fallback.
2. **Trusted root hash.** The expected root hash and its policy must be authenticated
   by a key or metadata chain rooted in the platform's trust anchor. A hash stored
   only beside the image it authenticates is not a trust anchor.
3. **Fail closed.** Missing metadata, unknown algorithms, invalid signatures,
   hash mismatch, unavailable required kernel features, and unsupported image
   formats must stop the boot or enter a separately verified recovery path.
4. **Immutable root.** The verified mapping is read-only. Mutable state is mounted
   separately and never overlaid in a way that can silently replace verified
   executables or libraries.
5. **No mutable-state boot dependency.** Btrfs stateful data must not be required to
   validate or mount the immutable system root or to reach recovery.
6. **No key material in Git.** Production private keys are provisioned through
   protected signing infrastructure/HSM or an equivalent secret store. CI uses
   ephemeral test keys only, clearly labelled as non-production.
7. **Reproducible provenance.** Every imported source is pinned to an immutable
   commit/tag and recorded with upstream URL, license, checksum, update policy,
   patch set, and owning adapter.
8. **Compatibility is proven per profile.** Do not infer ChromiumOS compatibility
   from Android AVB, generic UEFI, Raspberry Pi, Nerves, or standard dracut support.

## DwarFS + dm-verity composition

dm-verity verifies reads from a block device against a Merkle tree. DwarFS is a
read-only compressed filesystem image with its own userspace mounting requirements.
Therefore, BDFS must define and test an explicit composition rather than claiming
that a DwarFS mount is automatically dm-verity protected.

The candidate design is:

1. Build a deterministic DwarFS image and record its exact byte length and digest.
2. Place the image in a fixed, aligned, immutable block-image region (or a dedicated
   image partition). Keep its dm-verity hash tree in a separately addressed region
   or dedicated hash partition, as required by the selected verity format.
3. Generate the dm-verity tree and root hash using a pinned, interoperable tool.
4. Authenticate the root hash and all parameters (data/hash block sizes, algorithm,
   salt, data-block count, offsets, format version, image identity) through the
   platform's trusted metadata/signature mechanism.
5. In early userspace, create a read-only dm-verity mapping over the image block
   region. Only after the mapping is active and verified should BDFS mount the
   DwarFS image through that mapping.
6. Verify the DwarFS mount is read-only and that no alternate unverified path can
   be selected. Then perform the platform-appropriate root handoff.
7. Keep the mutable Btrfs state volume separate and mount it only after the
   verified root is established.

This design is **conditional** on proving that the selected DwarFS userspace
mounting method can consume a dm-verity-backed read-only block device in the
target initramfs and remain available through the root handoff. If the current
DwarFS implementation requires a regular file or FUSE daemon in a way that cannot
be preserved safely during switch-root, the image format or boot design must change.
Do not claim support until this is tested on real kernels and target boards.

The hash tree may be appended to the image or stored separately; choose one format
per profile and encode it in a versioned manifest. Never infer offsets from file
size at boot without authenticated metadata.

## Proposed BDFS layout

Keep `boot/` focused on first-party integration code and declarative manifests:

```text
boot/
  doc/
    boot-integration.md
    verified-boot-verity.md
  dracut/
    90bdfs/                 # first-party dracut module
  initramfs/
    hooks/                  # first-party initramfs-tools hooks
    scripts/                # first-party early-boot scripts
  profiles/
    generic-linux/
    chromiumos/
    uefi-avb/
  verity/
    manifest.schema.json
    profiles/
    adapters/
  provenance/
    sources.lock.json
```

Upstream source trees should live in a dedicated `third_party/` or submodule/vendor
area with licenses and pinned revisions. Do not place unrelated utilities, source
archives, private keys, or full upstream repositories directly in the runtime boot
directory. Build/install rules copy only required, audited artifacts into an initramfs.

## Source inventory and disposition

The following is an initial classification from the repository descriptions and
README material. It is not an approval to execute or vendor code. Each source still
requires a complete tree, license, commit, dependency, maintenance, and security
review before import.

| Project | Initial role | Disposition |
|---|---|---|
| `dracut-verity` | dracut module that mounts dm-verity volumes | **Candidate adapter.** Review module ordering, dependencies, root-hash trust, error handling, and dracut compatibility; adapt behind BDFS policy rather than blindly copying. |
| `go-dmverity` | Go dm-verity implementation; README claims ChromeOS and legacy formats, hash-tree operations, device activation, and root-hash signatures | **High-priority evaluation.** Verify exact format compatibility, cryptographic correctness, API maturity, license, tests, and whether device activation belongs in early userspace. |
| `verity-hash` | Rust image/hash verifier | **Build/CI verifier candidate.** Cross-check outputs against `veritysetup` and kernel dm-verity; not a replacement for kernel verification. |
| `verity-squash-root` | signed EFI binaries mounting a dm-verity-verified SquashFS root | **Reference architecture only.** Useful for studying signed boot artifacts and initramfs flow; SquashFS is not DwarFS and must not be treated as a drop-in. |
| `Project-VerityOps` | CI pipeline for AVB/dm-verity image generation, signing, tamper tests, SBOM/provenance | **CI/test pattern candidate.** Reuse ideas only after workflow and supply-chain review; ensure test keys cannot become production keys. |
| `meta-avb` | Yocto/OpenEmbedded AVB and dm-verity image/signing layer | **Optional build-system adapter.** Keep outside generic runtime boot code; audit key defaults and ensure ephemeral keys are never accepted for release builds. |
| `fec-standalone-for-AVBTool` | Android AVB Forward Error Correction utility | **Optional AVB-profile tool.** Not required for generic dm-verity or ChromiumOS vboot; inspect provenance, binary build, license, and platform fit. |
| `ex_verity` | Nerves/Raspberry Pi firmware signing and dm-verity image generation | **Platform reference only.** Useful for studying image generation and trusted root-hash delivery; its board assumptions and incomplete encryption/key-storage features preclude generic reuse. |
| `image-utils` | VM image manipulation for dm-verity/initrd | **Build/test utility candidate.** Inspect scripts before running; isolate image operations in disposable CI fixtures. |
| `verity` | Android dm-verity helper tools/scripts | **Android compatibility adapter only.** Review each tool and license; do not assume compatibility with ChromeOS or generic Linux. |
| `secure_boot` | QEMU/Debian Secure Boot scratchpad and demonstrations | **Documentation/test reference only.** It explicitly describes itself as a scratchpad and does not implement a complete OS filesystem verification chain. |
| `dm-verity` | README describes a patcher to remove dm-verity, force-encryption, and Secure Boot | **Quarantine / exclude from boot integration.** This purpose conflicts with BDFS's fail-closed verified-boot requirements. Do not vendor, execute, or expose it in production tooling. |
| `modelwrap` | Description and architecture pending | **Unclassified; do not import.** Inspect repository contents, license, origin, and actual function before assigning any role. |
| `verity-squash-root` and `image-utils` | Forked source repositories | Preserve upstream provenance and license notices; maintain local changes as explicit patches rather than silently absorbing upstream code. |

The supplied BDFS `boot/` directory already contains first-party initramfs-tools
and dracut integration. Its current image-update script uses SHA-256 and optional
GPG verification; that is an update-integrity mechanism, not a substitute for
kernel dm-verity. In particular, optional GPG verification that can be skipped
must not be represented as the root-of-trust for production verified boot.
A future change should introduce a separate strict verified-root profile and keep
the existing generic update workflow backward-compatible until migration is tested.

## Versioned manifest contract

A future `boot/verity/manifest.schema.json` should require, at minimum:

- schema version and platform profile;
- immutable image identifier, format, byte length, and digest;
- data and hash device identifiers resolved by the platform adapter (never
  hard-coded host paths in a portable manifest);
- data/hash block sizes, data-block count, hash-tree offset/layout, algorithm,
  salt, and verity format version;
- authenticated root hash and signature/key identifier;
- required kernel config/modules and initramfs capabilities;
- DwarFS version/format and mount options;
- read-only enforcement and failure policy;
- A/B slot identity, rollback index, and recovery policy;
- source/build provenance and reproducibility metadata.

The schema must reject unknown critical fields or unsupported algorithm/profile
combinations. Secret key paths and private key bytes must never appear in the manifest.

## Platform profiles

### Generic Linux / dracut

Use the BDFS dracut adapter as the integration point. Add dm-verity device creation
before the root-image mount; make dependencies explicit; verify the root hash
signature before activating the mapping; fail closed on any failure. Keep a
separate profile for initramfs-tools rather than assuming the dracut module can
be translated mechanically.

### ChromiumOS

ChromiumOS has a distinct verified-boot and partition contract. Preserve its signed
kernel partitions, GPT boot attributes, slot semantics, and board-specific disk
layout. Integrate with its existing dm-verity metadata and update/rollback
mechanisms. BDFS must not replace ChromeOS vboot or rewrite kernel/rootfs metadata
until a board-specific proof demonstrates equivalent or stronger verification.

The initial integration target is an **adapter and compatibility test suite**, not
a replacement boot chain. Keep the existing ChromeOS rootfs verity profile
operational while testing a DwarFS image as an alternate immutable payload.
Never require stateful Btrfs for boot verification or recovery.

### UEFI / Android AVB

AVB is a separate profile for devices/images using Android Verified Boot metadata.
Keep AVB vbmeta parsing, signature validation, rollback indexes, FEC, and dm-verity
parameters within this adapter. Do not translate AVB metadata into generic
parameters without validating every signed field and rollback constraint.

## Required validation before enabling any profile

- Cross-tool interoperability: compare generated roots/trees with upstream
  `veritysetup` and the target kernel's dm-verity implementation.
- Positive boot: valid image, valid signature, correct metadata, read-only root.
- Negative boot: mutate data blocks, hash blocks, root hash, signature, salt,
  offsets, block sizes, and metadata independently; every tamper case must fail.
- Trust-chain tests: replace image and root hash together; confirm unauthenticated
  metadata cannot authorize the replacement.
- DwarFS tests: truncated/corrupt image, unsupported version, FUSE/helper missing,
  mount failure, and read-only enforcement.
- A/B tests: interrupted update, stale slot, rollback index regression, recovery,
  and power loss at every update boundary.
- Platform tests: ChromiumOS board/VM images and vboot behavior; UEFI Secure Boot
  VMs; AVB images only on the AVB profile.
- Supply-chain tests: pinned revisions, license inventory, SBOM, provenance,
  reproducible builds, vulnerability scans, and no production secrets in CI.
- Regression tests: existing BDFS initramfs-tools and dracut workflows continue
  to work for users who do not enable verified-root mode.

## Implementation sequence

1. Finish source audit and create a pinned source/provenance registry.
2. Define and validate the versioned verity manifest and profile interfaces.
3. Add a strict dm-verity adapter for one supported initramfs backend.
4. Add DwarFS-over-verified-block-image prototype in disposable VM tests.
5. Add ChromiumOS compatibility adapter and board-specific image tests.
6. Add AVB/FEC only as a separately gated profile.
7. Enable release builds only after tamper, rollback, recovery, and key-management
   tests pass.

Until those gates pass, all new verified-root functionality remains opt-in and
experimental. No existing boot configuration, disk, partition, key, or installed
system is modified by this architecture document.
