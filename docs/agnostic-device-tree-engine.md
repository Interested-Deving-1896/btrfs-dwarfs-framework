# Agnostic Device Tree Engine

## Purpose
The BDFS Agnostic Device Tree Engine is the common lifecycle and interoperability
layer for hardware-description artifacts. It connects board support to BDFS kernel,
boot, image, and virtualization pipelines without coupling the framework to one
board vendor, Linux distribution, bootloader, or artifact store.

## Core responsibilities
- Catalog device-tree sources and compiled artifacts with immutable provenance.
- Model board identity, architecture, compatible strings, kernel expectations,
  bootloader consumers, overlays, and binding references.
- Validate manifest structure and compatibility claims before build planning.
- Normalize and compose explicitly selected overlays in a deterministic order.
- Support future DTS/DTB/DTBO import, export, conversion, and packaging adapters.
- Produce audit records and content hashes for every derived artifact.

## Interoperability model
1. Hardware target — board/model, SoC, architecture, and compatible strings.
2. Kernel contract — kernel family/version and applicable device-tree bindings.
3. Boot contract — bootloader/firmware consumer and supported artifact format.
4. Artifact contract — source format, overlays, includes, output format, hashes.
5. Provenance contract — upstream URL, immutable revision, license, and derivation.

No generic architecture label is sufficient to establish board compatibility.
Compatible strings and binding validation are target-specific evidence, not a
substitute for testing on hardware.

## BDFS integration points
- Kernel framework: associate device-tree artifacts with kernel build targets.
- Boot/image engine: stage validated artifacts in image build roots; no implicit
  writes to a live EFI, firmware, or boot partition.
- Architecture matrix: track ARM, RISC-V, and x86_64 support independently.
- Incus/KVM/VM pipelines: record virtual firmware and machine-model requirements;
  device trees apply only where the virtual platform consumes them.
- Blended namespace: store sources, generated artifacts, and provenance as
  versioned BDFS-managed content.

## Current implementation status
The first contract implementation lives in integrations/device-tree:
- device-tree.schema.json defines the v1alpha1 JSON manifest.
- plan.py validates and normalizes metadata and emits a deterministic plan.
- A Raspberry Pi 4 fixture demonstrates metadata shape only.
- Unit tests exercise normalization, required fields, and rejection behavior.

This stage is offline and plan-only. It does not compile device trees, resolve
includes, download upstream code, inspect physical hardware, configure bootloaders,
write firmware partitions, or flash devices.

## Governance and release gates
Schema evolution must be versioned. Upstream sources must be pinned to immutable
revisions and reviewed for license compatibility. Compiler adapters (such as dtc)
and kernel binding validation require isolated CI fixtures and compatibility
evidence. Real-device testing and all privileged boot-media operations remain
separate gates.
