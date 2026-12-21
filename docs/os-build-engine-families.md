# BDFS OS Build Engine: Family and Backend Contract

## Purpose

BDFS is the shared OS build-engine layer for independently versioned operating
system families. Its existing Debian, Devuan, and Ubuntu userspace pipeline
work is the initial distribution-family scope. The engine architecture should
allow additional families without coupling their source trees, toolchains,
licenses, package managers, or release qualification.

The existing Linux Distro Build Pipeline is incorporated as the first
implementation lane, not replaced by a parallel builder. Its current work is
split across the BDFS userspace/profile and build tracks:

- BDFS #29 owns Debian/Devuan/Ubuntu multi-architecture userspace and rootfs
  support and its distro-specific adapters.
- BDFS #102 owns the Linux kernel-based environment/userspace build pipeline
  and its staged execution/artifact lifecycle.
- BDFS PR #67 defines the Debian-family profile contract.
- BDFS PR #169 adds a nine-target Debian/Devuan/Ubuntu **BDFS userspace
  compile matrix**. It builds the BDFS daemon and CLI in distro containers.
  This is useful build evidence, but it is not itself a rootfs/image builder,
  package-profile qualification, kernel build matrix, or complete OS pipeline.
- BDFS #154 coordinates the wider environments/userspace/packaging/kernel/
  boot/LFS/LKM/vendor integration audit.
- FSA #1197 and #1199 own orchestration/integration boundaries around BDFS;
  FSA #1220 is a read-only repository classifier/planner, not the distro
  build executor.

These tracks must be reconciled against their current PR heads before their
code is reused or described as complete. A draft PR, compile-only matrix, or
documentation contract is not proof of an end-to-end distribution build.

## Family coverage and qualification

| Family | Role | Initial qualification |
|---|---|---|
| Debian | Distribution userspace/rootfs pipeline | Existing #29/#102 work; qualify each release/profile/architecture independently |
| Devuan | Distribution userspace/rootfs pipeline | Existing #29/#102 work; qualify each release/profile/architecture independently |
| Ubuntu | Distribution userspace/rootfs pipeline | Existing #29/#102 work; qualify each release/profile/architecture independently |
| AOSP / Android | Android platform, kernel/GKI and product image pipelines | New family integration; source manifests and targets remain separately qualified |
| Gentoo | Source-based distribution and Portage-driven profiles | Planned family; no support implied |
| ChromiumOS | ChromiumOS platform/build and board/image pipelines | Planned family; no support implied |

The family list is an architectural scope, not a statement that every target
is currently implemented or qualified. Existing BDFS filesystem hierarchy,
directory-tree profiles, or a successful compile-only job are not themselves
proof of complete OS image-build pipelines.

## Reuse and ownership boundaries

- **BDFS OS-build core:** common job lifecycle, source provenance, immutable
  input resolution, isolated workspaces, caching, logs, artifact manifests,
  checksums, attestations, and provider-neutral status.
- **Linux distribution backend:** reuses the existing #29/#102 Debian,
  Devuan, and Ubuntu work; owns distribution/release-specific bootstrap,
  repositories, package operations, profiles, init/service behavior, and
  rootfs assembly.
- **Family backend:** owns other platform-specific source resolution,
  dependency/toolchain setup, build recipe, packaging, and target tests.
- **Target profile:** product, release, architecture, ABI, device/board,
  package set, kernel/ABI, boot layout, and output contract.
- **FSA:** owns forge/source discovery, immutable source pinning,
  authorization, orchestration, CI coordination, and evidence correlation.
  FSA's repository packaging planner must consume BDFS-owned schemas and
  manifests; it must not become a second OS builder or package manager.
- **Consumers:** Gkilinux, Waydroid Toolkit, Incus/KIM, KDE Neon Editions,
  and other integrations request builds through the versioned BDFS API; they
  do not duplicate build logic.
- **KPort:** retains ownership of native package recipe and package-manager
  semantics where its package backends are the selected delivery path.

No family backend may silently rewrite another family's source manifest,
toolchain, package database, or output namespace.

## Debian / Devuan / Ubuntu pipeline incorporation

The existing Linux pipeline is the first backend implementation, with a
staged path:

1. Reconcile #29's target/release/architecture support matrix and #67's
   headless-minimal, desktop-kde, and cloud-server profile contract.
2. Preserve #169's nine distro-container compile jobs as BDFS daemon/CLI
   build validation. Keep the kernel-module compile check a separate,
   explicitly non-blocking capability check until its semantics are improved.
3. Reuse #102's Linux pipeline milestones for target resolution, read-only
   planning, isolated userspace build, artifact verification, and later
   separately selectable kernel/module and boot-image stages.
4. Add distro-specific rootfs/bootstrap and package adapters only where the
   current source tree and upstream package metadata support them.
5. Emit the same versioned BDFS OS-build result/manifest shape for every
   backend, while retaining family-specific target and provenance fields.
6. Connect FSA through its existing source/orchestration and BDFS adapter
   contracts. FSA #1220 may supply a repository classification/plan; it is
   not a substitute for BDFS target/profile resolution or build execution.

The #169 matrix currently validates compilation of the BDFS daemon and CLI
inside nine target distro containers. Do not relabel those jobs as successful
rootfs builds or use their result to claim all nine targets are supported.
Debian 11 and Devuan 4 remain legacy/archive compatibility checks, not current
security-support claims. Ubuntu 26.04 and any other moving/future release
must be verified against the actual image/package repositories at run time.

The three distribution profiles remain independent. Devuan must retain its
own init/service adapter and must not be treated as Debian with a different
label. Ubuntu BootC remains outside this pipeline. The separate
`integrations/bootc` integration must remain unchanged.

## Common build lifecycle

Every family backend participates in the same evidence-bearing lifecycle:

1. Resolve and validate family, target, authoritative source manifests, and
   immutable revisions.
2. Acquire only declared inputs; verify source identity and hashes.
3. Prepare a pinned, isolated host/toolchain environment.
4. Execute the family-specific build recipe under least privilege and an
   explicit network/resource policy.
5. Package only declared artifacts into a family/target-isolated output tree.
6. Emit a machine-readable manifest with source pins, toolchain, recipe,
   environment, artifact hashes, license inventory, logs, and provenance.
7. Run target-specific qualification and report pass/fail/skipped/unavailable
   distinctly.

A compile, package, rootfs, kernel, boot-image, install, runtime, and device
result are different evidence classes. They must not be collapsed into one
generic `success` state.

## OS-build API and executable boundary

The service is a separate, versioned `bdfs-os` executable/API. It must not
overload the native `bdfs` filesystem CLI or repurpose `eggs-ai`, the
Penguins-Eggs assistant.

The common API contract is specified in
[`docs/os-build-api.md`](os-build-api.md). It defines a provider-neutral
request/result envelope and family-specific target payloads. The current
Waydroid Toolkit adapter uses the first family-specific profile,
`bdfs.android-build.v1`, invoked as:

```text
bdfs-os build android --request-stdin
```

The Android profile remains a consumer contract, not proof that the service
or Android backend exists. The Debian/Devuan/Ubuntu backend must implement the
same common lifecycle and result/evidence model while using its own
distribution target payload. Existing #29/#102/#169 work is the initial
implementation source; it must be reconciled before introducing duplicate
commands or moving existing build logic.

## Android / Gkilinux integration

Gkilinux owns the Android target inventory and GKI/overlay qualification
contracts. BDFS owns execution of an approved Android-family build recipe.
The Android backend must consume explicit upstream manifests and immutable
source revisions; it must not treat a local fork, toolkit repository, cached
checkout, or image mirror as the upstream source authority.

The Waydroid Toolkit is a consumer of the BDFS OS-build service. Its adapter
contract is `bdfs.android-build.v1`. The request is JSON on stdin; the image
manifest is JSON on stdout; logs are written to stderr. BDFS must implement
and test this contract before the toolkit adapter can run a real build.
No `penguins-eggs` dependency is required by this path.

## Non-goals and safeguards

- A common engine does not mean one universal build recipe.
- An exposed family or CLI option does not imply implementation or support.
- A successful compile job is not a rootfs, release, or target qualification.
- Proprietary inputs, signing keys, device secrets, and vendor components must
  remain separately controlled and must never be copied between targets.
- Unknown source identity, license, compatibility, or reproducibility must
  fail closed.
- BDFS consumers must not trigger privileged host setup or production
  activation implicitly.
- FSA orchestration and BDFS build execution remain separate; neither may
  bypass the Global Authorization Gate.

## Implementation sequence

1. Map and reconcile the existing #29/#102 pipeline and #169 matrix before
   broad source moves or a second implementation.
2. Publish the common versioned request/result contract and schema fixtures.
3. Stabilize the Debian/Devuan/Ubuntu adapter around the existing build graph
   and profile contracts.
4. Implement Android as a distinct family backend using Gkilinux's
   source/target inventory and qualification gates.
5. Add Gentoo and ChromiumOS as independent family backends, each with
   authoritative source manifests, isolated toolchains, target profiles,
   and independent tests.
6. Add fixture-backed offline tests before enabling live source sync or image
   builds.
7. Integrate consumers through versioned adapters and retain compatibility
   tests for each protocol version.

## Executable and product boundaries

Do not overload the existing `bdfs` filesystem CLI with operating-system
build commands. Do not repurpose the `eggs-ai` package as the OS build
engine: it is explicitly an AI agent for Penguins-Eggs. The OS build engine
must be a separately versioned `bdfs-os` service/CLI with family backends
and its own tests, dependency graph, and release lifecycle. It may reuse
approved BDFS libraries/contracts, but must not inherit Penguins-Eggs as a
mandatory runtime build dependency.


## ChromiumOS pipeline integration

The ChromiumOS backend should use
[Interested-Deving-1896/chromiumos-stage3](https://github.com/Interested-Deving-1896/chromiumos-stage3)
as a dedicated family recipe/source integration, with the following ownership:

- **chromiumos-stage3** owns its ChromiumOS stage3 build recipe and source
  adaptation. Its current `build.sh` selects a moving R144 release branch,
  resolves a kernel revision dynamically, initializes the ChromiumOS manifest,
  syncs upstream sources, applies local compatibility patches, and builds
  the `reven` board stage3 root. These inputs are not yet pinned as a
  reproducible BDFS build lock.
- **BDFS** owns the future ChromiumOS family backend, target/profile
  resolution, immutable source lock, isolated toolchain/workspace, execution
  policy, artifact manifest, provenance and qualification.
- **incus-image-server** owns downstream Incus image wrapping, image metadata,
  simplestreams serving and publication. Its existing ChromiumOS workflow
  and wrapper are integration evidence to reconcile, not a second BDFS
  build backend.
- **Incus Engine Subsystem (IES)** owns cross-component compatibility,
  integration contracts and end-to-end validation across build output,
  image publication, Incus import and guest lifecycle.

The current stage3 workflow is a useful initial implementation to adapt, but
must not be invoked by BDFS as an opaque privileged script until its mutable
source references, patch set, network dependencies, resource policy, output
contract and licensing are captured in a reviewed build definition. In
particular, a dynamically selected release branch and `git ls-remote`
kernel revision must be resolved to immutable commit IDs and recorded before
a reproducible build can be claimed.

The image-server repository contains a second, separate
`unified-image-server/chromiumos-stage3/build.sh` implementation. It currently
selects R146, while the standalone `chromiumos-stage3/build.sh` inspected here
selects R144. Its wrapper currently resolves `reven` tarballs from
`sebanc/chromiumos-stage3` and non-`reven` tarballs from
`OSPF1896/incus-image-server` releases; it does not currently select releases
from `Interested-Deving-1896/chromiumos-stage3`. These are materially
different source/recipe paths, not a single integrated pipeline.

Treat `Interested-Deving-1896/chromiumos-stage3` as the proposed canonical
owned recipe input for the BDFS backend. Before switching the image-server
wrapper or retiring its nested copy, compare board configs, patches, output
semantics, licenses and existing release consumers. Migrate deliberately and
preserve compatibility; do not silently switch a release source or build the
same board twice. Board names, architecture, image type and output format
must be explicit target-profile fields. Initial `reven` stage3 output is not
proof of `arm64-generic` or other board support.

## Incus Engine Subsystem and image delivery integration

IES and incus-image-server belong in the OS build pipeline as downstream
integration and delivery layers, not as additional OS build executors:

- **BDFS OS-build service:** produces immutable, content-addressed build
  artifacts and a machine-readable manifest. It does not publish them to
  production image channels by default.
- **IES:** maintains the cross-repository component registry, versioned
  compatibility contracts, integration test plans, and end-to-end evidence
  spanning BDFS, platform toolkits, the image server and Incus runtime.
- **incus-image-server:** validates and ingests approved artifacts, creates
  Incus-compatible metadata/wrappers where required, and serves images using
  simplestreams. Publication, signing, mirror replication and release
  promotion remain separately authorized operations.
- **Platform toolkits:** consume qualified images and own guest-specific
  lifecycle behavior. Waydroid Toolkit remains the Android/Waydroid consumer;
  Linux/macOS/Windows toolkits retain their platform responsibilities.

The intended path is:

```text
upstream sources + family recipe
          |
          v
BDFS bdfs-os build + evidence manifest
          |
          v
IES compatibility / integration qualification
          |
          v
incus-image-server validation + Incus image metadata
          |
          v
authorized publication to simplestreams
          |
          v
Incus / platform toolkit provisioning and runtime tests
```

Build completion, image wrapping, image ingestion, publication, mirror
replication, Incus import, boot, and guest runtime are distinct stages with
separate evidence and authorization. An image server's ability to serve an
image does not qualify the source build or the guest runtime. A successful
BDFS build does not authorize publication.

## Cross-component result contract

The common OS-build result should expose a content-addressed artifact
reference and provenance sufficient for downstream systems to verify inputs
without rebuilding them. IES integration evidence should link that artifact
reference to the exact component versions and Incus compatibility tuple.
incus-image-server ingestion should return a separate image record containing
its Incus image properties and storage identity. The publication result
must be distinct from both records.

The contract must preserve at least these independent evidence states:
source-resolved, build-complete, artifact-verified, image-wrapped,
image-ingested, integration-qualified, published, mirrored, imported,
boot-tested, and runtime-qualified. No downstream state may be inferred from
an upstream state.

## Linux distribution pipeline foundation projects

The following owned repositories are candidate reusable components of the Linux
distribution backend. They have different lifecycle roles and must remain
separately versioned behind BDFS adapters; they are not four interchangeable
rootfs builders.

| Project | Pipeline role | Reuse boundary |
|---|---|---|
| [linux-distro-stage3](https://github.com/Interested-Deving-1896/linux-distro-stage3) | Base stage3/rootfs bootstrap for Debian, Ubuntu, Devuan, Arch, Fedora, Alpine, Void, openSUSE and Gentoo targets | Primary initial Linux rootfs bootstrap adapter. Its distro scripts, release/architecture matrix and output tarball become explicit target-specific recipes. |
| [linux-distro-prefix](https://github.com/Interested-Deving-1896/linux-distro-prefix) | Gentoo Prefix layered on a selected distro/architecture stage3 | Secondary build stage that consumes a verified stage3 artifact and produces a distinct Prefix artifact; it is not a replacement for the base distro rootfs. |
| [linux-distro-recovery](https://github.com/Interested-Deving-1896/linux-distro-recovery) | Recovery ISO, UKI, disk-image, bootloader and filesystem-repair builders | Downstream recovery-image family and recovery tooling. It consumes an approved rootfs/kernel/recovery input; it must not be mistaken for the normal installed-OS rootfs builder. |
| [linux-over-the-air](https://github.com/Interested-Deving-1896/linux-over-the-air) | Linux and Android/AOSP update delivery and client/server runtime | Post-build update distribution and deployment lifecycle. It consumes signed/approved release metadata and artifacts; it does not own source compilation or rootfs creation. |

### Proposed composition

```text
BDFS target/profile resolution + immutable source lock
                         |
                         v
             linux-distro-stage3 adapter
                         |
                         v
           verified distro rootfs artifact
                 /               \
                v                 v
       linux-distro-prefix   normal OS profile
       (optional Gentoo      package/kernel/
        Prefix stage)        boot composition
                \                 /
                 v               v
             BDFS artifact manifest + qualification
                         |
              +----------+-----------+
              |                      |
              v                      v
 linux-distro-recovery       linux-over-the-air
 recovery media/UKI/ISO      update channels/client
              |                      |
              +------ qualified release artifacts
```

The diagram is a target architecture, not a claim that these adapters or
end-to-end workflows are already implemented.

### Initial code-level findings and required hardening

The current linux-distro-stage3/build.sh is a promising base bootstrap
implementation: it dispatches to distro-specific scripts, accepts distro,
release, architecture, output and job parameters, and emits a compressed
rootfs tarball plus SHA-256 sidecar. It currently requires root, deletes and
recreates its configured rootfs directory, may install QEMU packages on the
host, enables binfmt handlers, mounts host pseudo-filesystems into the
chroot, writes a public DNS resolver into the target, and performs live
network bootstrap operations. A BDFS adapter must therefore run it only in a
disposable isolated worker with a validated workspace, explicit network and
resource policy, no host credential exposure, and cleanup guarantees. Do not
invoke it directly against a developer or production host.

The linux-distro-prefix/build.sh consumes either a local stage3 tarball or
the latest matching release from linux-distro-stage3, then downloads the
Gentoo Prefix bootstrap script from a mutable upstream URL. The Prefix
artifact must record the exact stage3 input digest, Gentoo Prefix bootstrap
script commit/digest, patches, package repository snapshot, host/target
architecture and toolchain. A mutable releases/latest lookup or unpinned
bootstrap script is not acceptable for a reproducible BDFS build. The
existing Prefix pipeline's output is a Gentoo Prefix environment, not a
complete independent distro image.

linux-distro-recovery already exposes multiple independent builders through
its Makefile: Debian and Arch rescue ISOs, UKIs, verified UKIs, Buildroot
recovery images, GPT/MBR images and recovery utilities. Its audit integration
describes SBOM/license checks and optional attestations. These outputs need
their own recovery target profiles, source/license review, boot-mode tests,
and signing policy. Signing keys must remain outside build jobs unless a
separately authorized signing service is used. Recovery scripts that can
modify disks, boot entries or installed systems must never run as part of a
normal build or validation job.

linux-over-the-air describes a distro/architecture/filesystem/bootloader
agnostic update engine with client, server, engine, runtime, service and
packaging components, and configuration for channels and Android targets.
Its role starts after a release artifact is qualified. Before integration,
audit the actual update protocol, metadata authenticity, rollback behavior,
anti-replay/version policy, atomicity, bootloader integration, key custody,
client privilege boundaries and failure recovery. Do not let a build job
automatically publish an OTA channel or initiate device updates.

### Adapter and artifact rules

- BDFS must call declared adapters through a narrow request/result contract;
  it must not execute arbitrary shell strings supplied by consumers.
- Stage3, Prefix, recovery and OTA artifacts need different artifact types,
  schemas and evidence requirements. Preserve upstream artifact formats.
- Every input must be pinned by immutable commit/release identity and digest;
  every output must have a cryptographic digest, target tuple, recipe identity,
  toolchain/environment identity, license/SBOM references and build logs.
- A stage3 build pass does not prove package-profile, kernel, boot, recovery,
  OTA, device or runtime qualification.
- OTA publication, recovery media signing, image publication, mirror sync,
  device flashing and production activation are separate gated operations.
- Existing project CI workflows are evidence to inspect, not permission for
  BDFS to dispatch them or consume mutable latest artifacts.
- Preserve the source projects as independently maintained repositories.
  BDFS integrates them; it does not absorb or fork their code without a
  separate migration decision.

### Implementation order

1. Audit each project's current branch, workflow, target matrix, tests,
   source acquisition and artifact format; record exact default-branch SHAs.
2. Stabilize and fixture-test the linux-distro-stage3 adapter first,
   beginning with a narrowly selected Debian-family target already covered
   by BDFS #29/#102.
3. Reconcile the existing Debian/Devuan/Ubuntu pipeline before enabling the
   stage3 builder as an alternate path; select one authoritative route per
   target/profile and prevent duplicate builds.
4. Add optional Prefix as a separate Gentoo Prefix stage with pinned inputs.
5. Integrate recovery outputs after rootfs/kernel artifact contracts exist.
6. Integrate OTA only after release signing, metadata authentication,
   rollback and channel authorization are designed and independently tested.
7. Run fixture-backed offline tests first. Live builds, signing, publishing,
   mirror propagation and device updates remain separately gated.


## Standalone Linux Distro Build Engine repository

The Linux distribution family is being assembled in the standalone
[Linux-Distro-Build-Engine](https://github.com/Interested-Deving-1896/Linux-Distro-Build-Engine)
repository. That repository owns the distro orchestration layer and adapters
for stage3, optional Gentoo Prefix, recovery, and OTA. BDFS remains the
framework-level owner of OS build lifecycle, filesystem/image composition,
artifact provenance and qualification contracts. The standalone engine is a
consumer/provider integration boundary for this BDFS architecture, not a
replacement for BDFS and not a fifth upstream build source.

Its initial architecture, source-lock baseline and security boundaries are
tracked in the standalone repository. No upstream source is vendored, and no
live build or publication is implied by creating that repository.
