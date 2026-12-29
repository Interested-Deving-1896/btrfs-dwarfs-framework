# Agnostic Architecture & Hardware Engine

## Purpose

The BDFS Agnostic Architecture & Hardware Engine (AAHE) composes architecture and accelerator facts into a versioned, evidence-bearing platform profile. It is provider-neutral at its contract boundary and has four independently evaluated subengines:

- **Agnostic CPU Engine** — architecture, ABI, instruction-set features, topology, memory and virtualization capabilities.
- **Agnostic GPU Engine** — graphics/compute devices, APIs, driver/firmware pairing, memory and workload capabilities.
- **Agnostic NPU Engine** — neural accelerators, supported operations and precisions, runtime/compiler stack and model compatibility.
- **Agnostic TPU Engine** — tensor accelerators, supported tensor operations/precisions, runtime/compiler/toolchain and workload constraints.

A TPU is a capability class, not a vendor assumption. Providers may expose tensor accelerators through different device interfaces and runtimes. A device may also expose overlapping GPU/NPU/TPU-like functions; represent each claim under its actual provider evidence and do not duplicate or infer capabilities.

## Ownership and data flow

| Project | Authority |
|---|---|
| FSA | Shared contract governance, source admission, authorization, runners, workflow orchestration and cross-project evidence correlation |
| BDFS AAHE | Read-only host inventory; OS/userspace, kernel, firmware/boot, driver, runtime, RootFS/image and whole-system qualification |
| KPort | Compiler/toolchain, package ABI, dependency, package and build-artifact qualification |
| Device/vendor/kernel providers | Device-specific facts, firmware, drivers and runtime implementations |

BDFS consumes the shared FSA contract and contributes only BDFS-owned evidence. KPort consumes the same target identity and contributes package/build evidence. Neither integration transfers ownership of another project's facts or creates a second global registry.

## Evidence and compatibility semantics

Each subengine is independent: a missing GPU must not invalidate CPU evidence, and an unknown TPU must not be represented as an absent TPU. Empty or unavailable discovery sources are not proof of physical absence unless the provider's successful query semantics explicitly establish absence.

The profile distinguishes:

- **observed** — raw fact captured from a source, with provenance.
- **detected** — device or feature identity discovered; usability is not established.
- **build-target-supported** — a declared target is understood by a build system.
- **cross-build-validated** — a pinned cross-build completed for the target.
- **native-runtime-tested** — a workload ran natively on the exact target.
- **driver-validated** — the exact driver/firmware/device/kernel combination passed a named test.
- **workload-validated** — a named workload and software stack passed.
- **verified-supported** — all policy-required evidence for the stated scope is present and current.
- **unsupported**, **blocked**, and **unknown** — explicit negative, gated, or indeterminate states.

Mocked, emulated, virtualized, cross-compiled and physical/native evidence must remain distinguishable. A successful compile, advertised TOPS, vendor/model match, device node, installed driver, runtime presence or emulator result cannot independently establish native hardware support.

Every evidence item should identify its collection/test method, timestamp, source revision where applicable, host/device fingerprint, kernel, firmware, driver, runtime and toolchain versions as applicable, result, and artifact digest/URI when one exists. Stale, missing, contradictory or out-of-scope evidence cannot qualify a changed target.

### Enforced qualification evidence

The manifest validator enforces a minimum evidence floor for high-confidence states on CPU/GPU/NPU/TPU engines, individual capabilities and BDFS qualification domains:

- `cross-build-validated` requires a referenced, passing `cross-compiled` evidence item.
- `native-runtime-tested`, `driver-validated`, `workload-validated` and `verified-supported` require a referenced, passing `native-hardware` evidence item.
- `verified-supported` additionally requires a host fingerprint; `driver-validated` requires the tested driver identity/version; `workload-validated` requires both a device fingerprint and runtime identity.
- Evidence references must resolve to the profile's unique evidence registry. Evidence that is missing, failed, blocked, unknown or of the wrong kind cannot satisfy these claims.

These are minimum structural/provenance gates, not a substitute for a domain-specific qualification policy, trusted attestation, signature verification, freshness rules or independent review. The validator does not infer that evidence is trustworthy merely because a profile contains it. `observed`, `detected`, `build-target-supported`, `unsupported`, `blocked` and `unknown` retain their distinct meanings; detection remains non-qualifying.

## Provider adapter contract

Profiles declare `provider_adapters` to describe which read-only interfaces supplied observations or qualification evidence. The Linux inventory collector now emits declarations for its procfs CPU source, sysfs CPU topology source, collector-process ABI source, DRM discovery source and PCI display-class fallback. Each declaration has a stable provider ID, one domain, an explicit interface and interface version, an authority class, an execution boundary, `access: read-only`, and references to evidence records. Provider IDs must be unique and all evidence references must resolve.

This declaration is metadata, not an executable plugin manifest. It contains no command, arbitrary hook, module name to load, credential, write permission, or implicit invocation instruction. External tools and services are not run merely because a profile declares them. A future provider implementation must be separately admitted and authorized by the owning orchestration layer, and its output must still pass the same provenance and qualification rules. The schema deliberately does not let a provider declare writable access.

The initial Linux inventory provider can be represented with `procfs` and `sysfs` authority and in-process execution. Vendor/runtime providers may later use their own authority classes, but NPU/TPU classification remains unknown until such an adapter supplies authoritative evidence. Provider presence alone does not establish device capability or support.

### Provider result envelope

The provider declaration in a host profile is an admission reference, not a provider response. An admitted implementation may emit a separate result envelope validated by `schemas/bdfs/architecture-hardware-provider-result.schema.json`:

```sh
python3 scripts/bdfs-validate-manifests.py \
  --schema-kind architecture-hardware-provider-result \
  --document provider-result.json
```

The envelope binds the result to a stable provider ID, domain, interface and interface version; records a timezone-aware collection time and bounded status; and carries observations, evidence references, limitations and diagnostics. Observation states are deliberately limited to `observed`, `detected` and `unknown`. A provider result cannot directly assert build, driver, runtime, workload or verified-support qualification. Those claims remain in the profile and must pass the profile's evidence gates and the owning project's qualification policy.

The schema rejects additional top-level and observation fields, including command/hook payloads, and fixes access to `read-only`. It does not itself execute, install, enable, authenticate or authorize a provider; does not prove that a provider ID was admitted; and does not resolve result evidence references against a particular profile. The orchestrator must perform those admission, authorization, correlation and provenance checks before consuming a result. This envelope is a versioned interchange contract, not a plugin loader or security boundary.

## Safety model

The initial adapter is read-only and offline-testable. Discovery must not install or load drivers/modules, flash firmware, reset devices, reserve accelerator memory, change kernel parameters, alter host configuration, or activate boot/image state. Vendor utilities are optional providers and must be invoked only through explicit, bounded read-only adapters; never run arbitrary device-provided hooks.

Privileged qualification, physical-device testing, publication and deployment are separate capabilities with their own authorization and recovery plans. No secrets, signing keys or device credentials belong in profiles, logs or ordinary CI artifacts.

## Initial implementation boundary

The first read-only Linux inventory adapter is `scripts/bdfs-aahe-inventory.py`. It records CPU model/feature observations from `/proc/cpuinfo`, CPU package/core/online-processor and NUMA-node topology plus hypervisor indicators where exposed by kernel sysfs, and the inventory process's own machine/pointer-width/byte-order ABI; it also records GPU card/render-node observations from `/sys/class/drm` plus a conservative PCI display-class (`0x03`) fallback from `/sys/bus/pci/devices`; DRM and PCI observations resolving to the same device are deduplicated. The process ABI is explicitly scoped to the collector and must not be mistaken for a target userspace ABI. CPU flags, topology and hypervisor indicators remain `observed`, DRM card/render nodes and PCI display-class observations remain `detected`, and none of these states qualifies a driver, runtime, API or workload. Missing sysfs attributes are not interpreted as proof of absence. NPU and TPU remain `unknown` until authoritative provider adapters are implemented. The adapter supports `--sys-root` for deterministic fixture testing and `--output` for writing the generated profile.

This is an initial provider, not complete architecture or accelerator coverage. Non-Linux hosts, target CPU ABI qualification, non-PCI/non-DRM GPU providers, vendor-specific NPU/TPU providers, driver/firmware/runtime validation and workload qualification remain future work. The existing xnulinux host inventory remains a separate consumer-specific profile; its observations are not silently promoted into AAHE qualification.

Generate a read-only host inventory with:

```sh
python3 scripts/bdfs-aahe-inventory.py > architecture-hardware-profile.json
```

The versioned JSON Schema is `schemas/bdfs/architecture-hardware-profile.schema.json`. Validate a document with:

```sh
python3 scripts/bdfs-validate-manifests.py \
  --schema-kind architecture-hardware \
  --document profiles/architecture-hardware/example.json
```
