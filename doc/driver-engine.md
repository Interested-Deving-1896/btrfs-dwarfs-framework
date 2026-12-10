# BDFS Driver Engine

## Status

Architecture proposal tracked by [BDFS issue #97](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/97). This document defines a provider-neutral control plane; it does not claim that a universal driver implementation exists.

## Purpose

The BDFS Driver Engine coordinates driver development, compatibility assessment, lifecycle metadata, diagnostics, incident triage, and validation evidence. It integrates with native operating-system and kernel driver frameworks rather than replacing them.

The common core owns schemas, policy, provenance, capability negotiation, lifecycle state, evidence, and orchestration. Provider adapters own platform-specific semantics.

## Proposed logical layout

- driver-core: schemas, capabilities, compatibility, lifecycle, policy, provenance and evidence
- providers/linux: kernel modules, DRM/AMDGPU, PCI and USB
- providers/android: GKI and vendor modules
- providers/windows: driver packages and device installation
- providers/freebsd and providers/darwin-xnu: distinct kernel-family adapters
- providers/firmware-embedded and providers/userspace: separately scoped interfaces
- services: inventory, diagnostics, dependency/ABI analysis, signing-readiness, regression and triage
- workflows: source intake, build, test, package, release-readiness and lifecycle
- integrations: BDFS artifacts, Secure OS Engine and kernel build pipelines
- tests: fixtures, schemas, emulators, virtual machines and hardware-lab

This layout is logical. Components should be implemented only when a supported provider and tested contract exist.

## Core data contracts

Versioned records should cover:

- **Driver identity:** canonical source, upstream project, license evidence, maintainer, version, exact commit, patch stack, dependencies, SBOM and provenance.
- **Device identity:** vendor/device/subsystem IDs, bus, revision, firmware compatibility, architecture and privacy-minimized hardware fingerprint.
- **Platform compatibility:** OS and release, kernel version and ABI, architecture, configuration, toolchain, firmware interface, signing requirements and supported operations.
- **Capabilities:** probe method, result, version, confidence, evidence source, and whether a capability is native, emulated, optional or unsupported.
- **Lifecycle:** discovered, source-audited, configured, build-verified, emulator-tested, hardware-tested, signed, deployable, deprecated, unsupported or failed.
- **Incident:** symptom, severity, affected versions/devices, logs, crash signature, regression range, reproduction steps, workaround status, upstream issue and remediation.
- **Evidence:** source and artifact hashes, build environment, test environment, tool versions, result, timestamp, provenance chain and redaction record.

No single green status should imply all lifecycle gates passed. Hardware qualification and signing are separate attestations.

## Development and management workflows

1. **Discover:** read-only enumeration of devices, buses, loaded modules, driver bindings, OS/kernel versions and relevant firmware metadata.
2. **Intake:** resolve upstream origin, exact source revision, license, patch ancestry, dependencies, vulnerabilities and provenance.
3. **Develop:** invoke the provider's native build system in isolated workspaces; preserve patches and reproducible build metadata.
4. **Validate:** run static analysis, schema checks, ABI/config checks, unit tests, emulator/VM tests and hardware-lab tests as distinct levels.
5. **Package:** generate platform-native package metadata and SBOM/provenance; do not silently install.
6. **Release readiness:** check compatibility, signatures, support lifecycle, rollback artifacts and required human approvals.
7. **Operate:** collect read-only diagnostics, correlate regressions, prepare redacted incident bundles and route issues to the correct upstream/provider.
8. **Retire:** record end-of-support, known vulnerabilities, replacement drivers and migration constraints.

## Diagnostics and triage

The initial Linux provider should support read-only collection of kernel release/configuration/taint state; loaded module name, version, signer metadata and dependencies; PCI/USB/modalias identifiers and driver binding; relevant journal/dmesg excerpts and DRM/AMDGPU summaries; firmware version metadata; module build IDs and debug-symbol availability; and kernel oops/panic/crash references where available.

Triage should normalize symptoms and evidence while retaining provider-specific detail. It should identify likely regressions, compare known-good and failing configurations, and prepare bisect metadata. It must not claim root cause solely from log keyword matching.

All bundles must redact credentials, tokens, serial numbers, IMEIs, personal paths and other sensitive data. Raw memory dumps and firmware blobs require separate handling and explicit consent.

## Provider model

Linux, Android/GKI, Windows, FreeBSD, Darwin/XNU, embedded firmware and userspace drivers have distinct build, ABI, signing, packaging and lifecycle rules. A provider must declare exactly which operations and versions it supports. A generic core may orchestrate these providers, but must not flatten their semantics into false portability claims.

The Linux provider can begin with kernel module metadata and DRM/AMDGPU diagnostics. Android GKI/vendor modules should be a separate provider over Linux kernel interfaces. Windows INF/package management is not equivalent to Linux module management. FreeBSD and Darwin/XNU are independent kernel families.

## AMDGPU sparse virtual-memory work: an example intake

The [Phoronix report](https://www.phoronix.com/news/AMDGPU-Sparse-Gaming-Valve), dated 17 November 2026, describes Natalie Vock's proposed v2 AMDGPU patch series. It introduces a VM update context, targeted synchronization of freed mappings, batching and validation of pending mapping changes, and a proposed AMDGPU_GEM_VA2 ioctl. The stated goal is to reduce CPU overhead and GPU queue stalls in applications that issue many sparse resource updates, including some Proton games.

At the time of this proposal, this is a mailing-list patch series, not a generally available mainline feature. No quantified benchmark results were reported. Integration also requires compatible userspace Vulkan support (for example, RADV) to use the new interface; a kernel-only patch does not deliver the full benefit.

The Driver Engine should represent this as a tracked upstream change with exact mailing-list revision and patch hashes; upstream review/merge status and target kernel version; kernel ioctl availability and version/capability detection; matching Mesa/RADV support status; GPU family, firmware, kernel, Mesa, Proton and workload fingerprints; and frame-time/stutter distributions, CPU ioctl overhead, synchronization correctness and regression results.

Do not vendor an unreviewed patch series into stable kernel builds. Do not enable experimental behavior by default. Promote only after upstream maturity, userspace pairing, reproducible testing and explicit per-kernel acceptance.

## Safety invariants

- Default to read-only inventory and diagnostics.
- Never automatically load/unload modules, bind/unbind devices, install packages, flash firmware, update device firmware, or alter boot/security policy.
- Never enroll signing keys, access private signing material, or weaken Secure Boot.
- Never run untrusted driver binaries or firmware on the host; use isolated VMs/emulators and controlled hardware labs.
- Treat crash dumps, firmware, packages and source archives as untrusted and potentially sensitive.
- No raw secrets, signing keys, tokens, IMEIs, serials or private device identifiers in source, ordinary CI or public logs.
- No hardware test is inferred from emulator or VM results.
- Destructive or privileged lifecycle operations require separate explicit platform-specific approval and a tested rollback plan.

## Relationship to BDFS

BDFS remains responsible for workspace/artifact storage, integrity, provenance and validation contracts. The Driver Engine consumes and emits validated manifests and artifacts. It does not replace the Linux kernel build system, DKMS, distribution packaging, Windows driver servicing, Android build systems, or vendor firmware pipelines.

Coordinate with BDFS #14 (kernel backend), #32 (validation gate), #47 (upstream migration and LTS backports), #62 (CI repair), #80 (kernel-family-neutral core), and #97 (Driver Engine). The Secure OS Engine (#95) remains a separate trust-domain engine; shared evidence and device capability records do not merge their responsibilities.

## Initial delivery milestones

1. Schema and provider contract with validation tests.
2. Read-only Linux device/module inventory and deterministic redacted diagnostic bundle.
3. Linux ABI/config/dependency checks and AMDGPU/DRM triage fixtures.
4. VM/emulator-backed build and regression harness.
5. Separate Android/GKI, Windows, FreeBSD and Darwin/XNU provider proposals after their contracts are audited.
6. Opt-in lifecycle operations only after explicit approval gates and rollback validation.

No implementation milestone may bypass BDFS's existing validation baseline.
