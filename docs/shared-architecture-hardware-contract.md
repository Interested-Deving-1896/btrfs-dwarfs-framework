# BDFS integration: shared Architecture & Hardware evidence

BDFS consumes the shared FSA–BDFS–KPort contract published by KPort:

- Schema: [KPort architecture-hardware-capability.schema.json](https://github.com/Interested-Deving-1896/KPort/blob/main/schema/architecture-hardware-capability.schema.json)
- Contract guide: [KPort shared contract](https://github.com/Interested-Deving-1896/KPort/blob/main/docs/shared-architecture-hardware-contract.md)
- Integration tracking: [BDFS #148](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/148), [FSA #1192](https://github.com/Interested-Deving-1896/fork-sync-all/issues/1192), [KPort #63](https://github.com/Interested-Deving-1896/KPort/issues/63)

## BDFS-owned qualification

BDFS is authoritative for system-level evidence:

- target OS, distribution, release, userspace and ABI compatibility;
- kernel version/configuration and boot path;
- firmware, secure boot and platform constraints;
- driver availability and validation (including GPU/NPU device access);
- rootfs, filesystem, image and initramfs formats;
- successful image assembly, boot, installation and runtime tests.

KPort remains authoritative for its hardware detector vocabulary, compiler/toolchain, target triples and package build/ABI evidence. FSA remains authoritative for cross-repository discovery, provenance aggregation, controlled propagation and orchestration policy.

## Mapping existing BDFS detector output

The existing `scripts/hw-detect.sh` is a thin integration shim around KPort's detector. Its CPU/GPU/NPU output is detection evidence only. BDFS must not treat the reported tier as proof that a kernel, driver, rootfs or complete system image is supported.

Map observations into the shared contract as follows:

| Existing signal | Shared contract field | Qualification ceiling |
|---|---|---|
| `CPU_ARCH`, `CPU_TIER`, `CPU_FLAGS` | `subject.architecture`, `subject.microarchitecture`, `subject.cpu_features` | detected |
| `GPU_*`, `NPU_*` | `subject.accelerators[]` | detected |
| OS/release/kernel/userspace facts | `subject.operating_environment` | observed/detected |
| kernel/driver boot and runtime test | `qualification.state` + `evidence` | driver-validated or native-runtime-tested, only with test evidence |
| completed BDFS image qualification | `qualification.scope=bdfs-system-image` | verified-supported only after project acceptance tests pass |

## Required evidence discipline

1. Preserve missing hardware, firmware, driver and kernel facts as unknown; do not infer them from a vendor/model name.
2. Distinguish native hardware tests from QEMU/emulation and cross-build tests.
3. Include source revision, timestamp, method and test identifier wherever available.
4. Record distribution/release, kernel, firmware and driver versions as constraints when qualification depends on them.
5. A successful cross-build is not a boot test; a boot test is not a driver-validation test.
6. Do not grant runner, workflow, authorization, image publication or deployment permission through this data contract.

## Implementation sequence

1. Pin a reviewed KPort schema revision after its contract PR is accepted.
2. Add a BDFS adapter that maps detector and system-build evidence into the schema.
3. Validate fixtures for known, unknown, unsupported and partially tested hardware.
4. Bind the adapter to BDFS image/kernel/driver test workflows only after the evidence-producing jobs exist.
5. Publish only evidence whose provenance and qualification state can be reproduced.

This document establishes the consumer boundary; it does not claim that the adapter or full hardware qualification matrix is already implemented.
