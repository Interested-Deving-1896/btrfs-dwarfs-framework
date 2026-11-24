# xnulinux integration contract

## Status

**Evaluation only — not a supported BDFS feature.** This document defines the boundary for evaluating [Interested-Deving-1896/xnulinux](https://github.com/Interested-Deving-1896/xnulinux). It does not vendor, build, load, or execute xnulinux.

xnulinux runs the XNU kernel in a Linux-hosted environment through `xnu.ko` and the Foreign Kernel Interface (`fki.ko`). It is a privileged host-kernel workload, not a filesystem, container runtime, conventional hypervisor, or Linux kernel replacement.

## Why the boundary matters

The upstream project documents an arm64 host with pointer authentication (PAC), 4 KiB Linux pages, at least 16 GiB RAM with 8 GiB reserved for hosted XNU, and a user-provided macOS installation/system disk. It builds modules against the running Linux kernel. The boot script also changes IRQ affinity, manipulates memory/cache state, loads kernel modules, starts a GPU bridge, and can run a persistent systemd service.

The upstream production notes explicitly identify remaining stopgaps, including a fixed memory carve-out and `nokaslr` workaround, a merged OS cryptex/broken system-volume seal, AMFI/SIP relaxation, and unfinished dynamic memory-map handling. These are material limitations, not details BDFS may silently paper over.

## BDFS role

BDFS may eventually provide an optional host capability declaration, storage interoperability tests, and read-only preflight evidence. BDFS must not:

- make xnulinux a dependency of the filesystem, installer, initramfs, or default boot path;
- bundle or redistribute macOS binaries, system disks, trust caches, keys, or user data;
- assume a BDFS DwarFS image is a supported macOS system disk;
- modify host kernel command lines, IRQ affinity, CMA reservations, Secure Boot policy, module-signing policy, bootloader entries, or initramfs as a side effect;
- start, stop, load, unload, or restart hosted XNU automatically.

The hosted macOS disk and related trust material remain user-provided and outside BDFS images, packages, CI artifacts, and mirror outputs unless a separately reviewed design establishes otherwise.

## Capability gates

### 1. Read-only discovery

A future discovery tool may report, without mutation:

- host architecture and CPU features, including PAC;
- kernel release, build identity, headers, and module ABI information;
- kernel page size and relevant configuration;
- CMA/contiguous-memory availability and current memory map evidence;
- module-signing, Secure Boot, lockdown, and kernel taint state;
- candidate disk/storage topology and the selected configuration's provenance.

Unknown or unavailable facts must be reported as unknown, never inferred as supported.

### 2. Read-only preflight

Preflight must validate the exact host/kernel/module/configuration tuple and all required resources. It must fail closed for unsupported architecture, page size, CPU features, insufficient memory, incompatible kernel ABI/configuration, unsupported storage, missing recovery path, signature enforcement, or unverified module provenance.

Preflight must not reserve memory, change IRQ masks, install packages, build or load modules, alter boot arguments, start services, or touch the user's macOS disk.

### 3. Explicit host operation

Any future module load or hosted-XNU lifecycle operation is a separate privileged action. It requires a fresh successful preflight, exact target/configuration review, clear disclosure of host-wide effects, explicit confirmation, and a documented recovery/teardown path. A successful module insertion is not proof that hosted macOS booted or is healthy.

No automation may turn a build, package installation, BDFS mount, kernel update, or KDE Neon edition selection into an implicit XNU start.

## License and provenance

The upstream README documents file-level SPDX boundaries, including GPL-2.0-only and APSL-2.0 components, plus BSD-2-Clause-Patent, MIT, and upstream-derived GPU pieces. Preserve those boundaries file by file. Do not copy or vendor source until a path-by-path license/provenance review is complete.

The upstream README states that Apple binaries are not distributed and that the system disk is made from a user's own macOS installation. BDFS must not fetch, package, mirror, or publish Apple proprietary binaries or user trust material. Pin and audit all third-party source revisions used in any future build.

## Kernel consumer responsibilities

- **LiqXanMod:** prove compatibility against each supported arm64 kernel/configuration, including scheduler, PREEMPT_RT, CPU/IRQ behavior, memory carve-out, and exact running-kernel headers. Do not add this to the default build/install path.
- **Liquorix Unified Kernel:** prove compatibility against the actual arm64 config and kernel ABI; evaluate scheduler/timing and BDFS initramfs/root parameters independently.
- **XanMod Unified Kernel:** its arm64 configuration is described as a starting point requiring SoC/board-specific testing; do not equate an arm64 build with xnulinux support.
- **KDE Neon Editions:** prove edition-specific kernel, module-signing, Secure Boot, lockdown, package, and recovery compatibility. Never weaken platform security to force module loading.

Each consumer may declare support only after evidence for its exact kernel build and target hardware. BDFS owns the shared contract; consumers own their compatibility claims.

## CI and validation

CI is strictly offline and non-mutating:

- static source/configuration checks and license inventory;
- mocked capability/preflight and failure-path tests;
- module build checks only where toolchains and exact headers are available, without loading modules;
- schema and documentation validation.

Never run `insmod`, `rmmod`, `modprobe`, `systemctl enable/start` for xnulinux services, modify IRQ affinity, change boot parameters, reserve production CMA, reboot, or boot hosted XNU in CI.

Real-host validation requires a disposable, explicitly authorized arm64 machine and a separate test plan. It is not part of ordinary PR checks.

## Acceptance sequence

1. Complete license/provenance and third-party dependency inventory.
2. Publish a hardware/kernel/configuration support matrix.
3. Define a versioned, read-only capability and preflight schema.
4. Implement and test non-mutating discovery/preflight with mocks.
5. Prove BDFS storage/recovery interoperability independently.
6. Complete consumer-specific kernel and KDE Neon security reviews.
7. Conduct separately authorized disposable-host testing.
8. Only then consider a disabled-by-default, explicitly invoked integration.

Until these gates are met, xnulinux remains an external experimental project under evaluation, not a BDFS-supported capability.

## Architecture and hardware portability

The portability goal applies first to the framework and interfaces, not to an unsupported claim that hosted XNU runs on every architecture or device. Keep the control plane (CLI, configuration, discovery, validation, logs, test orchestration, and capability schemas) architecture-independent. Separate Linux host discovery from the XNU architecture adapter and from device backends.

The architecture adapter owns architecture-specific CPU entry/exception handling, MMU/page-table behavior, atomics, cache coherency, timers/IPIs, interrupt routing, and address-space assumptions. The device layer should independently model storage, networking, display/input, and graphics backends, with software fallbacks only where technically valid. Platform profiles should describe CPU features, kernel/module ABI, page granule, memory map/CMA, CPU topology, DMA/IOMMU, device backends, security policy, and recovery path.

Use explicit evidence states such as detected, buildable, module-build-verified, host-preflight-passed, hosted-XNU-boot-verified, and workload-validated. Unknown facts remain unknown. Successful compilation or architecture detection is not runtime support.

Keep arm64 as the only documented runtime baseline until other XNU machine-layer adapters pass independent build, preflight, disposable-host boot, and workload validation. Treat x86_64 and other architectures as feasibility targets only. Hardware-specific quirks belong in reviewable profiles/backends rather than scattered vendor/model assumptions. Host page size, memory layout, cache coherency, DMA, and interrupt semantics remain hard compatibility constraints.

The portability design must not relax the existing safety boundary: CI remains static/mock/offline; no module loading, IRQ changes, CMA reservation, boot-argument mutation, service enablement, firmware/device writes, or hosted-XNU boot without a separately reviewed and authorized disposable-host plan.
