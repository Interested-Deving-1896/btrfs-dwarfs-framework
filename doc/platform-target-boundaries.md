# Platform target boundaries

This document distinguishes BDFS core runtime support from cross-platform artifact orchestration and optional integrations. A build or package pipeline must not imply that the BDFS kernel module is portable to an operating system whose kernel and filesystem interfaces it does not implement.

## Support lanes

| Lane | Runtime model | BDFS relationship |
|---|---|---|
| Linux + BDFS | Native Linux kernel and userspace | BDFS core target: Btrfs/DwarFS integration, Linux kernel module, userspace tools and Linux boot/package hooks |
| Linux + xnulinux | Linux hosts XNU through xnu.ko and fki.ko | Optional Linux-hosted XNU capability; it is not a native FreeBSD or ravynOS implementation |
| FreeBSD | Native FreeBSD kernel and userland | Separate native target and adapter work; do not build or load the Linux BDFS kernel module |
| ravynOS | Native Darwin/XNU-based system and its own boot path | Separate native target; use ravynOS's own XNU, kernel-extension and EFI build/lifecycle interfaces |

## Required boundaries

1. **Do not label BDFS core as cross-kernel.** The current top-level build compiles a Linux kernel module and uses Linux kernel build headers. Btrfs and DwarFS capabilities must be detected independently from package or artifact format support.
2. **Separate artifact portability from runtime portability.** A manifest, source archive, provenance record, documentation bundle, or offline validation tool may be portable without making the kernel module or filesystem stack portable.
3. **Keep native operating-system adapters separate.** FreeBSD and ravynOS require native implementations for their own kernel, filesystem, package, boot and service interfaces. A shared schema may describe artifacts and capabilities, but it must not hide OS-specific execution behind a false common runtime abstraction.
4. **Keep xnulinux Linux-hosted.** Its Linux kernel modules and Linux host services are not FreeBSD kernel modules and are not a ravynOS boot path. Do not create freebsd-xnu or RavynOS-xnu forks from xnulinux.
5. **Fail closed on unsupported combinations.** A target profile must state its host OS, target OS, architecture, kernel ABI, required filesystem capabilities, boot integration and supported artifact types. Unknown or contradictory combinations are unsupported, not silently downgraded.

## Portable integration contract

Cross-platform orchestration may share these data concepts:

- source identity and immutable source revision;
- target OS, target architecture and target kernel ABI;
- capability declarations with explicit supported, unsupported or unknown values;
- artifact format, digest, provenance and build-tool versions;
- validation results and evidence references.

The contract must not claim that a Linux kernel module can be installed on FreeBSD or ravynOS. Each native lane owns its build adapter and validation suite. Shared metadata validation should remain unprivileged and must not perform installation, boot changes, module loading, signing or flashing.

## Acceptance criteria for new native lanes

- The native upstream build and licensing requirements are identified.
- The target kernel, userland, package and boot interfaces are documented.
- A target-specific adapter exists; Linux-only scripts are not reused as if they were portable.
- CI validates manifests and source metadata without privileged host changes.
- Hardware qualification is reported separately from compile or packaging success.
- Unsupported capability combinations are rejected with actionable reasons.
