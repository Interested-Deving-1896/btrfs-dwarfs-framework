# Liqxanmod as the default BDFS kernel provider

## Decision

Liqxanmod is the preferred/default kernel provider for BDFS-managed Linux builds.
BDFS remains the filesystem, storage, image, and namespace framework; it does
not become a kernel fork. Kernel compilation and lifecycle are delegated to the
LKF/LKM kernel engines.

The initial checked-in profile is an x86-64 provider declaration pinned to the
Liqxanmod repository revision recorded in
`profiles/kernel/default-liqxanmod-x86_64.json`. The profile is a reproducible
integration contract, not permission to install or activate a kernel on the
host.

## Responsibilities

- **Liqxanmod** supplies the hybrid XanMod + Liquorix/Zen kernel build logic and
  workload profiles.
- **LKF** resolves the target architecture, kernel source revision, toolchain,
  configuration fragments, patch series, and build outputs.
- **LKM** handles package/module lifecycle and coordinates installation only
  when a caller explicitly requests it.
- **BDFS** consumes kernel build artifacts and builds its optional
  `bdfs_blend`/BDFS kernel modules against the exact target kernel headers and
  configuration. BDFS boot, image, and storage code must not assume a particular
  scheduler or kernel provider.

## Important source/build constraints

The Liqxanmod driver currently fetches XanMod source by a moving branch name
and resolves Liquorix patch versions dynamically. Pinning this repository's
commit alone does not pin those external inputs. Before a release build, LKF
must materialize a lock record containing the exact XanMod commit, Liquorix
patch archive digest and version, every additional patch revision, toolchain
identity, configuration digest, and generated artifact digests.

The upstream build driver's default operation includes installation. BDFS
automation must call a build-only path (equivalent to `make build-only` or
`--no-install`) in an isolated build root. It must never run the default
install target on the build host. Cross-builds must set the target architecture
and microarchitecture explicitly; host autodetection is not a target-device
policy.

## Compatibility and fallback policy

- Liqxanmod is the default provider selection.
- XanMod and Liquorix remain selectable fallback/provider modes through
  Liqxanmod; they are not silently merged into a device profile if their
  patches conflict.
- The selected profile must be built for the target's supported kernel ABI,
  CPU baseline, modules, firmware, and bootloader contract.
- A failed or unavailable Liqxanmod build must not silently switch a deployed
  machine to another kernel. Fallback selection is an explicit build-profile
  decision and must be recorded in provenance.
- Existing installed kernels remain untouched until the resulting package,
  modules, initramfs, signing, rollback, and recovery have passed the target
  platform's validation suite.

## ChromiumOS boundary

The generic Liqxanmod profile is not a ChromeOS kernel image. ChromiumOS-stage3
must use its own ChromeOS kernel-source adapter and preserve the selected
ChromeOS release branch, board configuration, kernel ABI, vboot signing,
kernel A/B slots, GPT attributes, rootfs pairing, rollback, recovery, and
module packaging. See the ChromiumOS-stage3 kernel-provider design document.

## Acceptance gates

1. Pin all upstream source and patch inputs; generate an SBOM and provenance.
2. Build in a disposable isolated environment without host installation.
3. Validate configuration and module ABI for each target architecture.
4. Build BDFS kernel modules against the exact Liqxanmod output and run BDFS
   unit/integration tests.
5. Validate boot, suspend/resume, storage, networking, filesystem, and workload
   profiles on virtual and physical targets.
6. For ChromeOS, pass the additional vboot, signed-image, slot, rollback,
   recovery, and board test matrix before selecting Liqxanmod for a booted
   image.

Until these gates pass, this declaration selects Liqxanmod as the BDFS
provider preference but does not change any installed or booted kernel.
