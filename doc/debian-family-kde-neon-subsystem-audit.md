# Debian-family and KDE Neon pipeline: BDFS subsystem audit

**Status:** architecture audit and proposed integration contract  
**Scope:** `environments/`, `userspace/`, `packaging/`, `kernel/`, `boot/`, `lfs/`, `lkm/`, `src/`, `bin/`, `abstraction/`, `bandwidth/`, `ci/`, `cmd/`, and `vendor/`  
**Consumers:** Debian, Devuan, Ubuntu, and KDE Neon Editions  
**Related tracking:** BDFS #154, #149, #152, #148, #151, #150, #135; FSA #1197/#1199; KDE Neon Editions #23.

This document records what the current tree indicates and how the pieces should be composed. It is not a claim that all targets are already packaged, bootable, or runtime-tested. It does not change runtime behavior.

## 1. Executive finding

BDFS is not currently one homogeneous OS build system. The repository contains at least four distinct product layers:

1. **BDFS filesystem core:** the C userspace CLI/daemon, out-of-tree kernel module, boot/initramfs hooks, and filesystem lifecycle tools.
2. **Kernel lifecycle/build management:** the separate Python `lkm/` subsystem, which manages kernel providers and locally built kernel packages. This is not the BDFS filesystem kernel module.
3. **GitLab Enhanced/storage services:** Go-based `abstraction/`, `cmd/`, `bandwidth/`, and LFS lifecycle adapter code, plus Incus workspace/supervisor integration.
4. **Eggs-AI application:** `src/`, `bin/eggs-ai.js`, and `packaging/eggs-ai.service`. This is a separate application packaged in the same repository, not the BDFS C filesystem userspace.

The build pipeline should make these boundaries explicit. A directory name alone is not a product or packaging boundary; package ownership should follow actual build targets and runtime dependencies.

## 2. Directory-by-directory audit

| Directory | Observed responsibility | Pipeline role and integration |
|---|---|---|
| `environments/` | Workspace image and supervisor composition; the workspace Dockerfile builds/installs BDFS userspace and supporting tools for GitLab Enhanced workspaces. | Build disposable Debian-family build/test environments and runtime workspace profiles. Parameterize distro/release/arch; keep privileged BTRFS/FUSE tests in a separate isolated profile. Do not make the GitLab workspace image the default installed desktop/server environment. |
| `userspace/` | Native CMake project for `bdfs` CLI and `bdfs_daemon`; C11, optional tests/ASAN, optional GitLab Enhanced integration. | Primary BDFS userspace build input. Produce staged install trees and package manifests per target profile. Keep `BUILD_GITLAB_ENHANCED=OFF` in the base build; optional Go/Python components belong in separately declared packages or extras. |
| `packaging/` | Contains `eggs-ai.service`, an Eggs-AI Node service unit. It is not presently a BDFS .deb packaging tree. | Keep Eggs-AI packaging separate from BDFS core. Introduce explicit package subtrees/recipes (for example `packaging/debian/` or per-package source packages) only after checking repository conventions. Do not rename or repurpose the existing service asset. |
| `kernel/` | Out-of-tree `btrfs_dwarfs.ko` module built through Kbuild against `KDIR`; module install invokes `modules_install` and `depmod`. | Build against the exact target kernel headers/config/ABI. Package per kernel ABI/flavour, or use a carefully tested DKMS-style build if adopted. Never assume a module built on the CI host is installable on every distro kernel. |
| `boot/` | BDFS image update, initramfs-tools hook/scripts, dracut module, systemd timer/service, maintenance and identity-check helpers. Installer can rebuild initramfs and enable units. | Package boot assets separately and install them only when selected. Detect/declare initramfs backend; provide systemd and non-systemd service integration where needed. Rebuilding initramfs and activating boot integration are privileged install-time operations, not ordinary CI steps. |
| `lfs/` | LFS storage adapter that snapshots via BFG and demotes/prunes through BDFS; documents graceful no-op behavior when optional binaries are absent. | Optional storage backend integration for GitLab Enhanced. Depend on the BDFS CLI/daemon only when enabled; validate the configured storage path and ensure failures do not silently discard LFS objects. |
| `lkm/` | Separate Python kernel manager: provider inventory, install/remove/hold, local kernel artifacts, and build/remix commands. | Kernel package selection and lifecycle orchestration for target images. Consume immutable package metadata and compatibility evidence. Keep separate from the `kernel/` BDFS module build. Do not install, remove, or switch host kernels in ordinary CI. |
| `src/` | README describes Eggs-AI TypeScript agents, providers, knowledge, HTTP/MCP server, and Eggs-GUI bridge. | Separate Eggs-AI application build/package lane. It may be included in an edition as an optional application, but it is not a dependency of BDFS filesystem functionality. |
| `bin/` | `bin/eggs-ai.js` is a Node entry point importing the compiled Eggs-AI app. | Eggs-AI executable/package entry point. Keep it with its own Node build/runtime dependency metadata; do not fold it into the `bdfs` binary package. |
| `abstraction/` | Search results identify Go configuration loading for GitLab Enhanced, with defaults/local/cloud/environment-variable layering. | GitLab Enhanced service/control-plane configuration. Model optional BDFS settings here, but keep credentials/secrets out of generated package manifests and images. |
| `bandwidth/` | Go artifact eviction helper can call `bdfs demote` and optionally pin the resulting archive to IPFS. Current `main` still has the destructive fallback; draft PR #177 proposes fail-closed retention and a dedicated module-aware test lane. | Optional artifact cold-storage integration. **High-priority data-safety issue:** until #177 is merged and verified, destructive fallback can delete the only artifact copy after archive failure. The proposed fix retains the source on missing BDFS, failed demotion, invalid/empty archive, sync failure, or configured IPFS pin failure. Its current verification is structural, not DwarFS mount/read-back integrity. |
| `ci/` | Includes Incus privileged profile and self-hosted runner setup for loop devices, BTRFS mounts, and FUSE. The documented runner setup is GitLab-oriented. | Split ordinary unprivileged build/test jobs from privileged filesystem integration jobs. Reuse Incus for disposable BTRFS/FUSE integration where authorized; never make privileged execution a default package build requirement. Add GitHub/GitLab adapters without making either CI vendor the source of build truth. |
| `cmd/` | Search results identify `cmd/gitlab-enhanced/` Cobra CLI commands, including LFS lifecycle integration. | GitLab Enhanced command-line product. Package separately from BDFS CLI; integrate by calling a stable BDFS CLI/API contract rather than importing BDFS internals. |
| `vendor/` | Previously inspected contents include `book-engine/`, `infra-dashboard/`, and `unified-agnostic-api/`; this is a mixed collection, not evidence that every entry is an upstream dependency. | Classify each component as first-party, maintained fork, upstream pin, or generated asset. Record source URL, immutable commit/digest, license/SPDX, patches, build recipe, target consumers, and update owner. Do not bulk-package the whole directory. |

### Important boundary clarifications

- `kernel/` is the BDFS filesystem kernel module. `lkm/` is a kernel-management subsystem. They exchange package/ABI metadata, not source code or runtime responsibilities.
- `userspace/` means BDFS's native C CLI/daemon. It must not be conflated with the general Debian/Devuan/Ubuntu userspace root filesystem or with Eggs-AI's TypeScript application.
- `packaging/`, `src/`, and `bin/` currently identify Eggs-AI assets. They should remain independently buildable and installable.
- `abstraction/`, `cmd/`, `lfs/`, and `bandwidth/` are optional GitLab Enhanced/storage service integrations, not mandatory dependencies for a minimal BDFS filesystem installation.
- BDFS's DwarFS image/archive format is an artifact/rootfs delivery option; it is not a replacement for Debian source packages, .deb dependency metadata, or repository signing.

## 3. Proposed Debian / Devuan / Ubuntu / KDE Neon target model

Use one versioned target-profile schema, with explicit values rather than distro-name conditionals scattered through Makefiles and shell scripts. Each build record should include:

- distribution identity and exact release/codename;
- architecture and ABI (for example amd64, arm64, i386 only when explicitly supported);
- libc/toolchain baseline and minimum supported kernel;
- kernel package/flavour and exact headers package/version for module builds;
- init system and service integration backend;
- initramfs backend (initramfs-tools, dracut, or none);
- package format and repository channel (.deb/apt for these four consumers);
- selected features (BDFS core, boot support, LKM, GitLab Enhanced, Eggs-AI, desktop integration);
- build dependencies versus runtime dependencies;
- test profile and evidence level;
- source commit, package version, artifact SHA-256, and provenance/SBOM references.

KDE Neon should be modeled as its own consumer profile with its exact Ubuntu base/release and KDE Neon-specific repository/package overlay. It should inherit compatible Ubuntu base behavior only where the profile explicitly confirms it; do not treat “Ubuntu-based” as proof that every Ubuntu release/package combination is interchangeable.

Devuan needs a first-class service/init policy. Do not assume systemd units are active or even installed on every Devuan configuration. Keep the filesystem CLI/daemon usable independently of optional service-manager integrations, and provide a tested SysV/OpenRC-compatible path if those are supported by the selected Devuan profile. Ubuntu and KDE Neon profiles can select systemd where confirmed. Debian profiles must state their selected init system rather than infer it from the distribution name.

## 4. End-to-end pipeline and artifact hand-offs

```text
FSA source/origin discovery + immutable source pins
                     |
                     v
          BDFS source/vendor manifest
                     |
          +----------+---------------------------+
          |                                      |
          v                                      v
 BDFS C userspace build                  Kernel source/build inputs
 (CLI + daemon)                          (target headers/config)
          |                                      |
          v                                      v
 staged install tree                    btrfs_dwarfs.ko per ABI
          |                                      |
          +------------------+-------------------+
                             v
                package assembly (.deb)
          +------------------+---------------------+
          |                  |                     |
          v                  v                     v
     BDFS core         optional boot/          optional LKM
     CLI/daemon        initramfs package      kernel package tools
          |                  |                     |
          +------------------+---------------------+
                             v
                target rootfs / image assembly
                  (Debian / Devuan / Ubuntu /
                     KDE Neon edition profile)
                             |
             +---------------+----------------+
             |                                |
             v                                v
    environment/workspace              boot and runtime tests
    build/test profiles                (isolated, gated)
             |                                |
             +---------------+----------------+
                             v
             signed evidence + package manifest
                             |
                             v
              FSA verification / promotion gate
```

Optional service lanes (GitLab Enhanced, LFS, bandwidth/IPFS, Eggs-AI, vendor applications) attach to the assembled environment only when selected by a profile. They must not become implicit dependencies of the minimal BDFS core package.

### Package split proposal

Names below are logical package boundaries, not a claim that these packages already exist:

- `bdfs-userspace`: CLI, daemon, config, man pages, protocol/UAPI metadata where appropriate.
- `bdfs-kmod-<kernel-abi>` or a tested DKMS-style source package: exact ABI-bound module build/install path.
- `bdfs-boot`: initramfs-tools/dracut hooks, image updater and boot assets, with backend-specific dependencies.
- `bdfs-maintenance`: optional scrub/balance and scheduled maintenance units.
- `bdfs-autosnap`: optional package-manager hooks, separately enabled.
- `bdfs-lkm`: Python kernel lifecycle manager, optional and policy-gated.
- `gitlab-enhanced-bdfs`: optional LFS/BFG/BDFS adapters and service integration.
- `eggs-ai`: independent Node application/service, not a BDFS runtime dependency.

The exact split should follow Debian packaging policy and dependency analysis. Avoid one meta-package that pulls in privileged kernel, boot, GitLab, IPFS, Node, and desktop dependencies for every user.

## 5. Required integration contracts

### Source and vendor contract

Each component is pinned to an immutable commit or content digest and declares acquisition mode, upstream, license, local patch series, build system, supported target profiles, and responsible owner. Unknown licensing or mutable source refs fail the release gate. Submodules must be checked out at the recorded gitlink commit; do not treat a branch name as a reproducible version.

### Userspace and package contract

CMake configure/build/install must support a clean staging root (`DESTDIR`) without writing to the host. The build must not require root. Build and runtime dependencies are separately enumerated. Optional GitLab Enhanced build steps must not download or execute arbitrary dependencies during a default BDFS build.

### Kernel and LKM contract

The BDFS module artifact records kernel release, architecture, compiler/toolchain, config/header identity, module vermagic, and SHA-256. LKM records kernel family/provider/flavour and exact package identity. A BDFS module must be rebuilt or explicitly validated for each target kernel ABI. Liqxanmod/Liquorix/XanMod selection remains an independent kernel policy; the LKM tri-kernel profile must not be inferred from the existence of a `bzImage` or a local source tree.

### Boot contract

Boot integration is opt-in and profile-specific. Package installation may stage hooks and units, but initramfs regeneration, boot entry changes, kernel switching, and reboot activation require explicit operator action and a recovery path. Image update verification must fail closed when required checksum/signature policy cannot be satisfied.

### Environment contract

Environment manifests name the exact target profile, package digests, service backend, mounts/devices/capabilities, network policy, resource limits, health checks, and teardown rules. A workspace container requiring privileged BTRFS/FUSE access is a dedicated CI/runtime class, not a generic user workspace default.

### Artifact retention contract

BDFS archive creation, checksum verification, and any IPFS pin must complete before an original artifact is eligible for deletion. Missing BDFS, failed demotion, failed checksum, or failed pin must retain the original unless the owner explicitly selects a documented non-archival deletion policy. The current bandwidth helper's fallback-to-delete behavior should be treated as a data-loss risk and fixed before enabling archival eviction in production.

## 6. CI and validation gates

| Gate | What it proves | What it does not prove |
|---|---|---|
| Static/schema validation | Target and component manifests are well-formed and internally consistent. | That software builds or runs. |
| Native userspace build | CLI/daemon compile on the selected build image and architecture. | Kernel module compatibility or runtime filesystem behavior. |
| Package build/lint | .deb artifacts, metadata, dependencies, file ownership and maintainer scripts are valid. | Successful installation/boot on a real target. |
| Kernel module build | Module compiles against the exact selected headers/config. | Module loads or works on physical hardware. |
| Unprivileged unit tests | Pure logic and non-privileged behavior pass. | BTRFS/FUSE/loop integration. |
| Isolated privileged integration | Disposable Incus/VM can exercise BTRFS/FUSE/loop workflows and clean up. | Hardware certification or safe host installation. |
| Install/upgrade/rollback test | Package lifecycle and rollback work in a disposable target VM. | Support for other releases/architectures. |
| Native hardware qualification | Exact hardware/kernel/boot stack is validated. | Universal support for the distro family. |

Current `main` now has a real `tests/run-unit-tests.sh` entrypoint, `scripts/validate-incus-profile.py`, FHE/DTE JSON schemas, and `scripts/bdfs-validate-manifests.py`. The C unit-test runner deliberately executes four self-contained targets (`policy_engine`, `socket_dispatch`, `exec_wrappers`, and `copyup_job`) while legacy UUID/compression/job-allocation tests remain excluded pending source repair. The profile fixture set is still only an initial Debian 12 amd64 minimal fixture; Devuan, Ubuntu, KDE Neon, package, kernel ABI, boot, and privileged BTRFS/FUSE admission remain unproven. The optional bandwidth Go package still needs its own module-aware test lane; draft PR #177 adds one, but no successful result is claimed. Existing CI documentation describes a privileged Incus runner for BTRFS mounts, loop devices, and FUSE; keep that lane isolated and gated.

## 7. Priority order

1. **Correct the ownership map and baseline:** confirm actual file inventories, licenses, build systems, submodule gitlinks, current CI workflows, and all package/service entry points.
2. **Complete the target/component/artifact profile set:** extend the existing FHE/DTE schemas and Debian 12 amd64 minimal fixture with verified Debian, Devuan, Ubuntu, and KDE Neon profiles. Validate dependencies and reject mutable pins, ABI mismatch, unknown required license, unsafe paths, and undeclared artifacts.
3. **Separate package lanes:** build BDFS C userspace first; package Eggs-AI and GitLab Enhanced independently; make optional components explicit.
4. **Repair artifact retention safety:** remove implicit destructive fallback from BDFS-backed bandwidth eviction; add tests for absent BDFS, failed demotion, failed verification, and successful archive hand-off.
5. **Add target-specific kernel and boot builds:** exact headers/ABI matrix; initramfs-tools/dracut and service backend selection; no host install in CI.
6. **Compose environment profiles:** minimal/headless, server/runner, KDE desktop edition, and privileged filesystem-test profiles.
7. **Integrate FSA orchestration:** FSA resolves/pins sources, schedules builds, collects attestations and promotes only validated artifacts; BDFS remains authoritative for its schemas, packages, filesystem semantics and environment runtime policy.
8. **Run exact-head tests:** build/package/test every declared release and architecture; report missing coverage honestly. Keep PRs draft until required checks pass.

## 8. Explicit non-goals and safety boundaries

This audit does not authorize installing packages on a live machine, loading/unloading modules, changing kernel selection, regenerating a live initramfs, editing GRUB/systemd-boot/EFI/NVRAM, changing Secure Boot keys, publishing apt repositories, signing releases, or promoting artifacts to production. Those actions need their own target-specific authorization and rollback evidence.

No support claim should be made solely because a package compiles on Ubuntu or because KDE Neon is Ubuntu-based. The evidence record must identify the exact release, architecture, kernel ABI, init system, initramfs backend, and test level.

## 9. Current evidence and open questions

Observed in the inspected tree at the audit baseline:

- Top-level Makefile builds the BDFS kernel module and C userspace as separate targets.
- CMake has daemon/CLI/test/ASAN options and leaves GitLab Enhanced opt-in.
- Kernel Makefile builds an out-of-tree module against `KDIR`.
- Boot installer supports initramfs-tools and dracut and can regenerate initramfs when run without dry-run.
- `packaging/eggs-ai.service`, `src/`, and `bin/eggs-ai.js` belong to Eggs-AI.
- LFS adapter invokes BFG/BDFS as optional lifecycle helpers.
- Bandwidth helper on `main` still has a destructive fallback after failed archival; draft PR #177 proposes fail-closed behavior and module-aware Go tests, but remains unmerged.
- The current main branch has a Debian 12 amd64 minimal profile fixture, FHE/DTE schemas, manifest validation, and a four-target unprivileged C test runner; this is not distro-family or runtime admission evidence.
- CI runner documentation requires privileged Incus for BTRFS/FUSE/loop integration.
- LKM's separate provider/retention policy is already being addressed in BDFS PR #150; its documented blocker is that the Liqxanmod provider is not yet registered.

Before implementation, confirm the exact inventories and ownership of `vendor/`, `environments/supervisor/`, and any packaging/build metadata not represented by the files inspected in this audit. The current tree contains multiple products and should not be bulk-refactored based on directory names alone.
