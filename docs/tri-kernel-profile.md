# BDFS Tri-Kernel Profile Contract

**Status:** proposed, opt-in architecture. This document does not enable a boot profile, install kernels, or modify host boot state.

## Purpose

Coordinate three independently maintained Linux kernel families with a stable preference and recovery order:

| Role | Kernel family | Policy |
|---|---|---|
| Primary/default | Liqxanmod | Preferred normal boot target |
| Fallback 1 | Liquorix Unified Kernel | First fallback |
| Fallback 2 | XanMod Unified Kernel | Second fallback |

The three kernel projects remain separate source, patch, build, package and release authorities. “Tri-kernel” means an ordered set of three independently installable kernels, not a combined kernel binary or a merged patch stack.

## Ownership

- **BDFS** owns the versioned profile contract, source/artifact identity, compatibility evidence, policy validation and lifecycle reporting.
- **Liqxanmod**, **Liquorix Unified Kernel** and **XanMod Unified Kernel** own their respective kernel source trees, configurations, patch provenance, build pipelines and packages.
- **KDE Neon Editions** owns Neon/Ubuntu package resolution, edition composition and target-specific bootloader integration.
- No consumer may silently substitute another family when a role is unavailable.

## Profile identity and evidence

A future machine-readable profile must pin, per role:

- canonical source repository and immutable commit/tag;
- kernel release, config digest, patchset digest and toolchain identity;
- target distro/release/architecture and package artifact hashes;
- image, matching headers, modules, initramfs and required firmware dependencies;
- signing state, Secure Boot/lockdown compatibility and package provenance;
- BDFS module compatibility evidence for the exact kernel build;
- bootloader adapter and verified recovery semantics.

Evidence is tracked independently: `planned`, `source-pinned`, `package-built`, `package-verified`, `installed`, `boot-entry-verified`, `boot-verified`, `workload-validated`, `blocked` or `unsupported`. A package build or module compile does not establish bootability.

## Required behavior

1. Discover installed kernels read-only and identify them by verified package/source metadata, not filename or version heuristics.
2. Produce a dry-run plan with Liqxanmod primary, Liquorix first fallback and XanMod second fallback.
3. Keep all three packages installed side-by-side where package policy allows. Protect all profile members from LKM cleanup and autoremove.
4. Preserve the currently working distro kernel and a separate recovery entry.
5. Validate exact architecture, kernel ABI/config, headers, initramfs pairing, root-device parameters, required storage drivers, module signing and Secure Boot policy.
6. Add bootloader-specific adapters only for tested GRUB/systemd-boot configurations. Boot-attempt rollback may be enabled only where the platform provides reliable boot-success accounting.
7. Keep package installation and boot-entry changes separate, dry-run first, reviewable and reversible. Existing default behavior stays unchanged until explicit opt-in.

## Boot fallback is not kexec

A bootloader fallback must work when the primary kernel fails before the operating system starts. kexec requires an already-running kernel and therefore cannot recover from a failed boot. The optional kexec contract in BDFS #132/#133 remains a separate, explicitly confirmed warm-handoff path; it is disabled by default and is not part of this fallback chain.

## BDFS kernel-module compatibility

BDFS must report module build and runtime evidence separately for each exact kernel artifact. Validate matching headers/build tree, kernel config, symbols/API, architecture, module signing and filesystem dependencies. A successful BTRFS/DwarFS module compile is not proof of a successful boot or correct filesystem behavior.

## Safety and validation

- Offline CI validates schemas, role ordering, provenance, package collisions, protected fallback retention and fail-closed behavior.
- Disposable VMs validate package coexistence, generated boot entries, simulated primary/fallback failure, recovery and BDFS filesystem smoke tests.
- Physical hardware qualification is a separate evidence tier.
- CI must not invoke kexec, reboot shared runners, install packages on hosts, mutate EFI/NVRAM, change Secure Boot, flash firmware or publish packages.
- Missing evidence is unknown/blocked, never a pass.

## Related work

- BDFS implementation tracking: [#146](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/146)
- KDE Neon consumer: [#26](https://github.com/Interested-Deving-1896/kde-neon-editions/issues/26)
- Optional kexec contract: [#132](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/132), [#133](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/pull/133)
- Kernel-family-neutral BDFS architecture: [#80](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/80)
