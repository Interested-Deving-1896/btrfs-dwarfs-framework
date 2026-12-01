# BDFS Kernel and Low-Level Systems Architecture

**Status:** architecture proposal and repository audit, 2026-11-27  
**Scope:** BDFS `kernel/`, `lfs/`, `lkm/`, and the related LKF/LKM/Liqxanmod projects, plus supporting BDFS directories.

This document defines intended ownership and integration boundaries. It does not claim that all integrations are implemented or that a kernel/module is safe to install.

## 1. Core distinction: kernel, module, manager and product

These are separate concerns:

| Component | Owns | Must not become |
|---|---|---|
| Linux kernel source/build | Upstream kernel source, Kconfig, compiler/toolchain, kernel image and headers | BDFS-specific filesystem product logic |
| [LKF](https://github.com/Interested-Deving-1896/lkf) | Generic kernel source/build/configuration, patch orchestration, architecture/toolchain builds, Kbuild interface | A kernel inventory manager or BDFS-only build script |
| [Liquorix Unified Kernel](https://github.com/Interested-Deving-1896/liquorix-unified-kernel) | Liquorix provider lineage and versioned source/patch/config exports | A hidden dependency fetched from mutable URLs by consumers |
| [XanMod Unified Kernel](https://github.com/Interested-Deving-1896/xanmod-unified-kernel) | XanMod provider lineage and versioned source/patch/config exports | A hidden dependency fetched from mutable URLs by consumers |
| [Liqxanmod](https://github.com/Interested-Deving-1896/liqxanmod) | The hybrid kernel product; consumes pinned Liquorix and XanMod inputs | The canonical owner of either provider's independent source lineage |
| [LKM](https://github.com/Interested-Deving-1896/lkm) | Kernel discovery, inventory, selection, install/remove lifecycle and user-facing management | A second implementation of kernel compilation |
| BDFS `kernel/` | BDFS filesystem kernel module source and its Kconfig/Kbuild integration | The complete distro kernel build framework |
| BDFS `boot/` | BDFS boot/initramfs integration and explicit boot operations | An implicit kernel installer or bootloader mutation path |

### Intended dependency direction

```text
Liquorix Unified Kernel ─┐
                        ├── pinned inputs ──> Liqxanmod ──┐
XanMod Unified Kernel ──┘                                 │
                                                          ├──> LKM manages kernel artifacts
Linux kernel sources ──> LKF build/config/Kbuild ─────────┘
                              │
                              └──> BDFS btrfs_dwarfs.ko
                                      │
                                      └──> BDFS filesystem runtime

BDFS boot/ and packaging/ consume verified outputs through explicit stages.
```

LKF is the reusable build foundation. Liqxanmod is a kernel product. LKM is a manager. BDFS owns its filesystem module and filesystem-specific runtime.

## 2. BDFS directory responsibilities

| Path | Observed purpose | Integration boundary |
|---|---|---|
| `kernel/` | Out-of-tree `btrfs_dwarfs.ko` module; `Makefile`, `Kbuild`, Kconfig and C sources | Build against an explicit kernel build tree. Prefer LKF's `kbuild module` interface after its contract is validated. |
| `lkm/` | Embedded Python kernel manager, provider abstraction and `LkfBuildProvider` | Existing BDFS bridge. Resolve canonical source ownership with the standalone LKM repository; do not let the copies drift silently. |
| `lfs/` | Go adapter for Git LFS object-store lifecycle, using BFG and BDFS snapshot/demote/prune operations | Optional storage adapter; it is not Linux From Scratch and does not build Linux kernels. |
| `vendor/` | Vendored book-engine, infrastructure-dashboard and Unified Agnostic API areas | Third-party/vendor integrations; not the Liquorix or XanMod kernel-provider layer. |
| `tools/` | Autosnap, BDFS pin helper, home-directory and setup/health utilities | Reusable operational utilities; call stable BDFS APIs/CLIs rather than duplicate core logic. |
| `cmd/` | GitLab-enhanced command implementation | Product-specific CLI commands and adapters. |
| `bin/` | Executable entry points (currently includes `eggs-ai.js`) | Thin launchers; delegate to maintained source modules. |
| `packaging/` | Desktop entry and systemd service definitions | Package integration only; do not perform privileged boot mutations during package build. |
| `ci/` | Runner configuration, Incus profile and host setup documentation | Reproducible build/test environments; prefer disposable VMs/containers for kernel and module tests. |
| `boot/` | Dracut, initramfs hooks/scripts, systemd generator and installer | Consumes validated artifacts. Installation and boot activation remain explicit, separate operations. |

## 3. BDFS module build contract

The current BDFS `kernel/Makefile` invokes Kbuild directly using `KDIR` (defaulting to the running kernel's build directory). It has build, clean, install, load and unload targets.

LKF already exposes `lkf kbuild module` with source, output, kernel build directory, architecture, compiler, LLVM and cross-compiler options. The intended integration is:

1. Select a verified kernel build artifact and its matching headers/build tree.
2. Pass its explicit `KDIR` and target architecture to LKF; never rely on LKF's host-kernel/host-architecture defaults for cross-kernel or cross-architecture builds, and do not pass `--install` in CI.
3. Build `kernel/btrfs_dwarfs` without installing or loading it.
4. Validate module compilation, modpost, symbols, vermagic and required kernel configuration.
5. Record the exact kernel source commit, config hash, toolchain, module hash and build provenance.
6. Package the module only after compatibility checks pass.
7. Keep installation, depmod, modprobe, initramfs regeneration and boot activation as separate privileged operations.

A module built against the currently running kernel is not automatically compatible with a different LKF/Liqxanmod kernel. Kernel release, configuration, ABI, symbols and toolchain must be matched.

## 4. LKF, LKM and BDFS ownership

LKF should own generic kernel builds and out-of-tree Kbuild operations. LKM should discover and manage kernel artifacts and delegate builds to LKF. BDFS should own its module and use the LKF interface; it should not embed another kernel builder.

**Audit finding:** the BDFS repository contains a Python `lkm/` implementation with a `KernelManager`, provider classes and an `LkfBuildProvider`. The standalone LKM repository's current default-branch tree contains `pyproject.toml`, tests, profiles and packaging metadata that declare a Python `lkm` package and console entry points, but does not contain that package directory. The declared wheel package and entry points therefore need to be reconciled with the checked-in source.

Until canonical ownership is resolved, treat the BDFS copy as an existing embedded implementation, not proof that the standalone LKM package can be installed. The preferred outcome is one canonical LKM implementation plus a thin BDFS adapter, or an explicitly versioned embedded implementation with automated drift checks.

## 5. Provider inputs and provenance

Liqxanmod must consume immutable exports from Liquorix Unified Kernel and XanMod Unified Kernel. LKF should provide a generic manifest/validation/build interface; it should not silently fetch mutable provider branches.

A future versioned input/build manifest should record at least:

- provider name, repository and immutable commit;
- base kernel release and source identity;
- architecture and target;
- ordered patch list and individual SHA-256 digests;
- kernel configuration source and digest;
- compiler, linker, toolchain versions and build flags;
- license and provenance metadata;
- output package/image hashes and SBOM/provenance references;
- for modules: target kernel release, vermagic, Module.symvers identity and module hash.

Consumers must reject missing pins, hash mismatches, incompatible base releases and ambiguous patch ordering.

## 6. CI and safety boundaries

CI may fetch pinned source, configure, compile, test, inspect, package into non-published artifacts and generate provenance in disposable environments.

CI must not, by default:

- install or remove a kernel or module on a persistent runner;
- run `modules_install`, `depmod`, `modprobe`, `insmod` or `rmmod` against the host;
- overwrite initramfs or boot files;
- modify GRUB, systemd-boot, EFI/NVRAM or Secure Boot state;
- reboot or invoke kexec;
- publish packages/releases before the relevant validation and release gate.

The distribution's known-good recovery kernel must remain available independently of any BDFS kernel profile.

## 7. Current implementation status and next gates

| Capability | Audit status |
|---|---|
| BDFS filesystem module source and direct Kbuild Makefile | Present |
| LKF generic kernel build and Kbuild module commands | Present; BDFS integration contract not yet proven |
| BDFS embedded LKM-to-LKF provider | Present in BDFS tree |
| Standalone LKM Python package source matching its packaging metadata | Not present in current default-branch tree; tracked for resolution |
| Liqxanmod consuming pinned Liquorix and XanMod Unified Kernel exports | Not yet proven; tracked by provider-consumption issues |
| End-to-end kernel + BDFS module artifact compatibility matrix | Not yet proven |
| Safe install/boot lifecycle with recovery validation | Separate future gated work |

### Tracking issues

- [BDFS architecture and integration boundaries #156](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/156)
- [LKF stable kernel and module build contract #10](https://github.com/Interested-Deving-1896/lkf/issues/10)
- [LKM Python package source and packaging #9](https://github.com/Interested-Deving-1896/lkm/issues/9)
- [Liqxanmod pinned provider consumption #45](https://github.com/Interested-Deving-1896/liqxanmod/issues/45)
- [Liquorix provider export #30](https://github.com/Interested-Deving-1896/liquorix-unified-kernel/issues/30)
- [XanMod provider export #27](https://github.com/Interested-Deving-1896/xanmod-unified-kernel/issues/27)

This document is an architecture baseline. It is not a declaration that the complete stack is already integrated, compiled, installed or boot-verified.


## 8. BDFS RootFS, package staging and kernel-artifact storage

BDFS is the filesystem/storage and target-environment composition layer for this stack. It does not replace LKF's kernel build engine or LKM's kernel lifecycle manager.

The intended artifact path is:

```text
Liquorix + XanMod pinned inputs
          │
          ▼
       Liqxanmod ───────┐
Liquorix standalone ───┼──> LKF kernel build / package outputs
XanMod standalone ─────┘                 │
                                        ▼
                          verified kernel artifact set
                                        │
                       ┌────────────────┴────────────────┐
                       ▼                                 ▼
              LKM inventory/selection          BDFS module build
              and lifecycle plan               via LKF Kbuild
                       │                                 │
                       └──────────────┬──────────────────┘
                                      ▼
                          compatibility/provenance gate
                                      │
                                      ▼
                        disposable RootFS/package staging
                                      │
                         ┌────────────┴─────────────┐
                         ▼                          ▼
                 BTRFS writable staging      verified read-only
                 + snapshots                 DwarFS archive
                         │                          │
                         └────────────┬─────────────┘
                                      ▼
                         BDFS blended namespace
                                      │
                                      ▼
                     explicit image / boot integration
```

BDFS responsibilities in this flow:

1. **Profile and policy:** use the Linux Kernel FHE and Linux Distribution FHE profiles to describe the target kernel, architecture, distro/release, package manager, RootFS, init system and filesystem layout. Keep kernel source trees, Kbuild output trees, package staging roots, installed RootFS trees and BTRFS subvolume topology as separate typed roots.
2. **Artifact intake:** accept only immutable, identified artifacts and manifests from LKF/kernel product pipelines. Validate hashes, architecture, kernel release, headers, modules, config identity, ABI/vermagic, signing metadata and provenance before staging.
3. **BDFS module compatibility:** build `kernel/btrfs_dwarfs` as an external module against the exact target kernel build tree and matching `Module.symvers`/headers. A successful compile is a build result, not proof of runtime compatibility or bootability.
4. **Package staging:** assemble kernel image, modules, headers, firmware dependencies, initramfs inputs and BDFS userspace components in an isolated, disposable target RootFS. Use the distribution-specific package adapter and verify package ownership/path collisions before creating an image.
5. **Storage lifecycle:** use a writable BTRFS subvolume for active staging and test mutations; snapshot before transformations; export verified, immutable build inputs or release artifacts to DwarFS for compact archival/distribution. Never demote or delete the active RootFS, active kernel, or the only recovery artifact as part of routine cleanup.
6. **Namespace composition:** expose the staged RootFS and versioned artifacts through a BDFS blended namespace. Preserve a clear distinction between a read-only DwarFS lower layer and the writable BTRFS upper layer; never treat an archive as a writable active RootFS.
7. **Deployment handoff:** BDFS produces a staged image/package and evidence bundle. LKM owns kernel inventory and lifecycle decisions; distro-specific boot tooling owns installation and boot-entry activation. These operations remain separate, explicit and reversible.

### Tri-kernel policy composition

The BDFS tri-kernel profile remains an ordered selection/recovery policy, not a merged source tree:

- Primary: Liqxanmod.
- Fallback 1: Liquorix Unified Kernel.
- Fallback 2: XanMod Unified Kernel.

Each role must retain its own immutable source identity, package identity, config/patch provenance, module compatibility evidence and boot validation state. BDFS may store and stage all three side by side, but it must not infer that one kernel can substitute for another when an artifact is missing or unverified. Preserve the distribution's independent known-good recovery kernel.

### RootFS profile admission

BDFS may remain the preferred/default RootFS framework, but a target profile is not supported merely because its schema validates. Admit each Debian, Devuan and Ubuntu release/architecture/deployment variant only after its package, init-system, usr-merge, module, initramfs, storage and disposable-VM tests pass. Desktop, server/cloud, Incus/container and immutable/bootc/OSTree profiles require separate evidence.

The BDFS kernel blend module and its userspace fallback are separate runtime implementations. The userspace fallback must not be assumed to provide early-boot RootFS mounting or kernel-module-equivalent behavior without dedicated initramfs and boot tests.

## 9. Target-kernel-safe initramfs integration

The current `boot/initramfs/hooks/bdfs` checks for the module under `/lib/modules/$(uname -r)/extra/`. During an initramfs build for a kernel other than the one currently running, `uname -r` can identify the host kernel rather than the target image kernel. This can cause the hook to omit the BDFS module from the target initramfs or inspect the wrong module tree.

Before enabling BDFS RootFS boot profiles:

- resolve the target kernel release and module root using the supported initramfs-tools hook interface, not the host's `uname -r`;
- fail clearly when the target module is absent, mismatched or has invalid vermagic instead of silently producing a boot image without a required module;
- verify BTRFS, FUSE, BDFS module, DwarFS/FUSE tools, required firmware and BDFS root configuration in the generated initramfs;
- build and inspect initramfs images for each exact target kernel in disposable environments;
- test successful mount, interrupted mount, missing-module and recovery paths in disposable VMs;
- keep initramfs generation, package installation, boot-entry changes and reboot as separate gated operations.

This is a concrete integration blocker for any profile that requires the in-kernel BDFS blend layer during early boot.
