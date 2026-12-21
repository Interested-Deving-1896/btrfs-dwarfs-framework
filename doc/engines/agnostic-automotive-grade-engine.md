# Agnostic Automotive Grade Engine

**Status:** proposal / initial integration contract  
**Issue:** [#294](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/294)  
**Initial provider:** Automotive Grade Linux (AGL)

## Purpose

The Agnostic Automotive Grade Engine makes BDFS a provider-neutral host-side framework for automotive software source intake, isolated build workspaces, test outputs, artifact provenance, filesystem snapshots and offline distribution.

It does not create an automotive operating system, control a vehicle, certify a product, or replace AGL's build and release infrastructure.

## Why AGL first

AGL is a Linux Foundation collaborative project with a shared Unified Code Base (UCB) and a broader software-defined-vehicle direction. Its documented scope spans in-vehicle infotainment, instrument clusters, telematics, connectivity, ADAS and related domains. AGL's SoDeV reference platform extends this into hardware-decoupled development using technologies including Linux containers, VirtIO, Xen and Zephyr.

As of this proposal, AGL's published Vibrant Vimba v22.0.0 release is based on Yocto Project Wrynose 6.0.2 and publishes SPDX SBOMs for available prebuilt images. These are upstream facts to record with source timestamps and links, not assumptions to hard-code permanently.

## Architecture and ownership

| Concern | Owner | BDFS responsibility |
|---|---|---|
| Automotive distribution, UCB and release semantics | AGL | Track upstream release/manifest identity and document integration points |
| Yocto/OpenEmbedded build semantics | Yocto / AGL layers | Describe isolated host workspaces and capture build inputs/outputs |
| GitHub source projects | GitHub provider | Read-only discovery, immutable commit pinning, provenance |
| Gerrit review projects and changes | Gerrit provider | Read-only change metadata; record project, branch, change/revision and review state |
| Workspace snapshots and filesystem lifecycle | BDFS | Snapshot, integrity-check, stage, export/import and retention metadata |
| VM/container test environments | Incus / QEMU / virtualization adapters | Describe isolated development/test targets where upstream supports them |
| Kernel/hardware enablement | Relevant kernel and platform projects | Link evidence; do not infer support from source availability |

Provider adapters must remain distinct. AGL's GitHub organization is not a complete catalog of AGL source: important source and review workflows also use the AGL Gerrit service and manifest repositories.

## Source intake model

1. Discover provider/project metadata using read-only requests.
2. Record the canonical upstream URL, provider type, project/repository, branch, immutable commit or Gerrit revision, license evidence, retrieval time and review state.
3. Reject or mark unpinned source records as non-reproducible.
4. Treat all upstream recipes, scripts, manifests, patches, build instructions and CI artifacts as untrusted input.
5. Produce a dry-run plan before any build execution.
6. Execute only in disposable, least-privilege, isolated workspaces after a separately reviewed execution design exists.
7. Capture the complete build-input manifest, output hashes, SBOM, signatures/verification evidence and toolchain metadata.
8. Stage outputs into BDFS-managed workspaces; snapshot and export only when licensing permits.

### Gerrit handling

The supplied AGL query, `status:open -is:wip`, is a discovery view of open, non-WIP changes. It is not a trusted source branch and must never be treated as approval to apply a patch.

The initial adapter is read-only. It records change number, project, branch, subject, owner/reviewer metadata where publicly available, current revision, status and URL. It does not fetch or execute patchsets, submit votes, abandon changes, or merge changes. A selected patchset requires explicit source pinning and human review before it can enter a build plan.

## Workspace and artifact contracts

The first implementation should define declarative records, not a privileged build runner:

- **Source record:** provider, canonical URL, project, branch, immutable revision, license, review status and observed timestamp.
- **Workspace profile:** host OS/architecture, Yocto/AGL release and manifest, layer revisions, build target, resource bounds, network policy and isolation requirements.
- **Dry-run plan:** resolved source records, expected actions, required resources, network requirements, outputs and explicit blockers.
- **Artifact record:** name/type, SHA-256 digest, source/build provenance, SBOM reference, license/redistribution status, signature evidence and BDFS snapshot/export identifiers.

Never treat a version label or branch name alone as an immutable source pin.

## Initial scope

- AGL provider catalog and metadata schema.
- Read-only GitHub and Gerrit source references.
- AGL/Yocto workspace profile and dry-run plan.
- Artifact inventory, hashes, SBOM and provenance references.
- Offline fixture validation and fail-closed handling.
- Documentation and links to upstream release/build documentation.

Deferred until separately designed and reviewed: executing Yocto builds in CI, fetching arbitrary Gerrit patchsets, privileged virtualization, hardware-in-the-loop, board flashing, firmware update, vehicle networking and deployment.

## Safety, security and legal boundaries

- No live-vehicle, ECU, CAN, LIN, automotive Ethernet, telematics endpoint or fleet access.
- No ECU flashing, firmware installation, OTA deployment, actuator control or vehicle configuration writes.
- No safety-critical runtime, control-loop or ADAS deployment path.
- No ISO 26262, Automotive SPICE, cybersecurity, homologation or regulatory-compliance claim without independent evidence and qualified assessment.
- No privileged credentials or host/device access in jobs processing untrusted upstream code.
- No automatic application or merge of open Gerrit changes.
- Network access, caches, toolchains and build inputs must be explicit and auditable.
- Preserve upstream notices and licenses; do not redistribute binaries or source where permissions do not allow it.
- A passing schema or fixture test is not evidence of automotive safety or product qualification.

## Current upstream references

- [Automotive Grade Linux](https://www.automotivelinux.org/)
- [AGL GitHub organization](https://github.com/automotive-grade-linux)
- [AGL Gerrit open, non-WIP changes](https://gerrit.automotivelinux.org/gerrit/q/status:open+-is:wip)
- [AGL documentation](https://docs.automotivelinux.org/)
- [AGL Vibrant Vimba v22.0.0 release notes](https://www.automotivelinux.org/blog/automotive-grade-linux-announces-vibrant-vimba-v22-0-0/)
- [AGL Unified Code Base](https://www.automotivelinux.org/software/unified-code-base/)

## Qualification gates

This proposal is not a completed engine implementation. Before enabling build execution, require:
1. reviewed provider and workspace schemas;
2. immutable manifest/layer revision resolution;
3. license and source-provenance checks;
4. isolated build execution design and threat model;
5. artifact integrity and SBOM verification;
6. independent human review;
7. target-specific validation evidence for any hardware claims.
