# BDFS OS Build Engine: Family and Backend Contract

## Purpose

BDFS is the shared OS build-engine layer for independently versioned operating
system families. Its existing Debian, Devuan, and Ubuntu userspace pipeline
work is the initial distribution-family scope. The engine architecture should
allow additional families without coupling their source trees, toolchains,
licenses, package managers, or release qualification.

Planned family coverage:

| Family | Role | Initial qualification |
|---|---|---|
| Debian | Distribution userspace/rootfs pipeline | Existing pipeline work; qualify each release/profile independently |
| Devuan | Distribution userspace/rootfs pipeline | Existing pipeline work; qualify each release/profile independently |
| Ubuntu | Distribution userspace/rootfs pipeline | Existing pipeline work; qualify each release/profile independently |
| AOSP / Android | Android platform, kernel/GKI and product image pipelines | New family integration; source manifests and targets remain separately qualified |
| Gentoo | Source-based distribution and Portage-driven profiles | Planned family; no support implied |
| ChromiumOS | ChromiumOS platform/build and board/image pipelines | Planned family; no support implied |

The family list is an architectural scope, not a statement that every target is
currently implemented or qualified. Existing BDFS filesystem hierarchy and
directory-tree profiles are not themselves proof of complete OS image-build
pipelines.

## Separation of concerns

- **BDFS core:** common job lifecycle, source provenance, immutable input
  resolution, isolated workspaces, caching, logs, artifact manifests,
  checksums, attestations, and provider-neutral status.
- **Family backend:** distribution/platform-specific source resolution,
  dependency/toolchain setup, build recipe, packaging, and target tests.
- **Target profile:** product, release, architecture, device/board, package set,
  kernel/ABI, boot layout, and output contract.
- **Consumers:** Gkilinux, Waydroid Toolkit, Incus/KIM, and other integrations
  request builds through a versioned API; they do not duplicate build logic.

No family backend may silently rewrite another family's source manifest,
toolchain, package database, or output namespace.

## Android/Gkilinux integration

Gkilinux owns the Android target inventory and GKI/overlay qualification
contracts. BDFS owns the execution of an approved Android-family build recipe.
The Android backend must consume explicit upstream manifests and immutable
source revisions; it must not treat a local fork, toolkit repository, cached
checkout, or image mirror as the upstream source authority.

The Waydroid Toolkit is a consumer of the BDFS OS-build service. Its adapter contract is
`bdfs.android-build.v1`, invoked as `bdfs-os build android --request-stdin`. This is a dedicated executable namespace: the existing `bdfs` binary manages BTRFS/DwarFS filesystem operations, and `eggs-ai` is a separate Penguins-Eggs AI assistant. Neither binary implements this OS-build protocol.
The request is JSON on stdin; the image manifest is JSON on stdout; logs are
written to stderr. BDFS must implement and test this contract before the
toolkit adapter can run a real build. No `penguins-eggs` dependency is
required by this path.

## Required backend lifecycle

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

## Non-goals and safeguards

- A common engine does not mean one universal build recipe.
- An exposed family or CLI option does not imply implementation or support.
- A successful job is not a release qualification.
- Proprietary inputs, signing keys, device secrets, and vendor components must
  remain separately controlled and must never be copied between targets.
- Unknown source identity, license, compatibility, or reproducibility must
  fail closed.
- BDFS consumers must not trigger privileged host setup or production
  activation implicitly.

## Implementation sequence

1. Map the existing Debian/Devuan/Ubuntu pipeline implementation and stabilize
   its shared lifecycle/API without broad source moves.
2. Land the versioned provider-neutral backend request/result contract.
3. Implement Android as a distinct family backend using Gkilinux's
   source/target inventory and qualification gates.
4. Add Gentoo and ChromiumOS as independent family backends, each with
   authoritative source manifests, isolated toolchains, target profiles, and
   independent tests.
5. Add fixture-backed offline tests before enabling any live source sync or
   image build.
6. Integrate consumers through versioned adapters and retain compatibility
   tests for each protocol version.


## Executable and product boundaries

Do not overload the existing `bdfs` filesystem CLI with operating-system build commands. Do not repurpose the `eggs-ai` package as the OS build engine: it is explicitly an AI agent for Penguins-Eggs. The OS build engine should be a separately versioned `bdfs-os` service/CLI with family backends and its own tests, dependency graph, and release lifecycle. It may reuse approved BDFS libraries/contracts, but must not inherit Penguins-Eggs as a mandatory runtime build dependency.
