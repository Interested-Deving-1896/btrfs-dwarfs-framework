# LKFM as a BDFS Kernel-Based Engine

**Status:** integration contract proposal; not an operational adapter.

Related work:
- [BDFS issue #210](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/210) — LKFM kernel security assessment and promotion gate
- [BDFS issue #156](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/156) — LKF/LKM/BDFS ownership boundaries
- [BDFS issue #80](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/80) — kernel-family-neutral BDFS core
- [LKF issue #12](https://github.com/Interested-Deving-1896/lkf/issues/12) — LKFM adapter contract and provenance

## Intended BDFS engine registration

Register LKFM under the stable engine identifier `lkfm`, display name **Linux Kernel Framework Manager**, and engine kind `kernel-based`. The machine-readable capability declaration is defined by `schemas/bdfs/lkfm-engine-capabilities.schema.json`.

BDFS should consume LKFM through a versioned adapter contract. BDFS remains responsible for filesystem/rootfs storage, image and deployment orchestration, and target environment integration. LKFM owns kernel framework coordination and kernel lifecycle policy. LKF remains the kernel source/configuration/Kbuild execution provider; LKM remains the inventory and lifecycle component until its functionality is migrated and parity-tested. FSA coordinates repository creation and cross-repository workflows.

The contract is intentionally not marked operational. The LKFM repository has not yet been created, and no stable LKFM CLI/API implementation is available to bind against. Do not invent a command line, endpoint, package name, or capability based only on the planned architecture.

## Migration and compatibility

BDFS currently contains an embedded `lkm/` implementation and an LKF build provider. These are existing behavior, not an invitation to create a second kernel manager. Before changing defaults:

1. Inventory every BDFS caller of `lkm/`, `KernelManager`, and `LkfBuildProvider`.
2. Define the LKFM API and version negotiation from the actual LKFM implementation.
3. Implement a BDFS adapter with offline mocks and explicit unsupported-capability results.
4. Run behavior-parity tests for inventory, build planning, package identity, install/remove planning, hold/lock, and recovery.
5. Migrate consumers individually; retain a compatibility adapter until parity and rollback are demonstrated.
6. Remove or deprecate embedded duplicate ownership only after the migration is verified.

Preserve source history, attribution, and the component licenses. The currently recorded LKF license is GPL-2.0-only; LKM declares GPL-3.0-or-later. Keep component licensing explicit and separate unless a documented compatibility review authorizes a different distribution arrangement. Never silently relicense either component.

## Security boundary

Every kernel artifact must be bound to immutable source revision, configuration digest, toolchain identity, build provenance, artifact digest, package identity, and relevant module ABI. Security assessment and patch verification must refer to that exact artifact/source identity; a kernel version string alone is insufficient.

All production promotion paths must require a successful, fresh security assessment and complete provenance. Missing, stale, contradictory, or unverifiable evidence is **unknown** and blocks promotion. Local-package and last-build paths must not bypass the same gate. Protect the currently running and known-good recovery kernels.

The adapter must default to read-only inspection and dry-run planning. It must not implicitly install modules, rewrite initramfs, change bootloader entries, write EFI/NVRAM or firmware, change Secure Boot, reboot, or invoke kexec. Privileged lifecycle actions require a separate explicit authorization, a target-specific plan, and a verified recovery path. Hardware or boot validation belongs in disposable VMs or separately authorized test hosts.

## Ageless Linux profile engine

Ageless is initially a Debian-derived system profile/conversion-tooling integration, not an independent kernel source family. Its profile schema is `schemas/bdfs/ageless-system-profile.schema.json`.

- The selected Debian release and architecture must be evidenced, not guessed.
- Kernel source, package identity, release, and architecture inherit from that Debian base until an independently verifiable Ageless kernel source/release exists.
- The Ageless distribution repository is a conversion/tooling input. The website, website-content repository, and Store are ecosystem/documentation/catalog inputs, not kernel source providers.
- The conversion script must be pinned by immutable revision and SHA-256, audited for touched paths and rollback behavior, and tested only in a disposable environment.
- This profile is inspect-only. Do not execute conversion scripts on the host or perform production migration through BDFS.

The account forks under `Interested-Deving-1896` must be recorded separately from upstream `agelesslinux` provenance. Do not treat a fork as the upstream source merely because it is the locally controlled copy.

## Current limitations

This document and its schemas establish contracts only. They do not register an operational engine, invoke LKFM, change kernel installation behavior, claim Ageless release/architecture support, or authorize production kernel promotion. The next implementation stage depends on creating LKFM from LKF + LKM with history and licensing preserved, then binding this contract to the real API and adding schema/adapter parity tests.
