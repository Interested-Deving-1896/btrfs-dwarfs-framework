# Platform-agnostic MicroG capability architecture

## Goal

BDFS must expose a reusable MicroG capability across the BDFS stack, rather than treating MicroG as an Android-ROM-only feature. A target may enter through a BDFS integration, environment, userspace, build/release pipeline, or a Git project orchestrated by FSA. The same capability model, provenance rules, compatibility decisions, and evidence contract apply regardless of entry point.

This is a platform-agnostic integration and orchestration goal, **not** a claim that the Android MicroG implementation can execute natively on every operating system. MicroG implements Android framework/service APIs. A non-Android target is supported only where it supplies a compatible Android runtime/container/compatibility layer or a separately qualified adapter that can host the required APIs. Otherwise the planner must report `unsupported` or `adapter-required`; it must never label the target supported merely because it passed through BDFS.

## Scope and entry points

The MicroG capability is discoverable from all of these BDFS surfaces:

- `integrations/`: OS, distro, image, container, compatibility-runtime and third-party integration adapters.
- `environments/`: target environment descriptors and their owning environment lifecycle.
- `userspace/`: userspace composition, service/API availability and owning userspace lifecycle.
- BDFS build, blend, artifact, verification and release pipelines.
- BDFS Blended Namespace: immutable verified artifacts in the DwarFS lower layer; mutable target-specific configuration/state in the Btrfs upper layer.
- Git projects/repositories admitted through an FSA release pipeline: FSA supplies repository/source/revision and release evidence; BDFS performs target qualification/build/composition where configured. A Git repository by itself is not proof that MicroG can run on its target.

No parallel environment manager, userspace manager, package manager, release orchestrator or namespace implementation is introduced.

## FSA release-pipeline integration boundary

The current FSA `OTA Release` workflow is not, by itself, a general-purpose source-to-build release engine: it delivers configured OTA payloads to opted-in repositories listed in `config/ota-registry.yml`. Its current registry is empty on the inspected default branch. Therefore, the user's broader requirement—any Git project intentionally admitted through an FSA release pipeline—requires a dedicated FSA→BDFS handoff/admission contract or an extension to the appropriate FSA release engine. It must not be implemented by treating every repository in the OTA registry as a MicroG build target or by silently changing OTA delivery semantics.

The handoff should carry a repository identity, immutable commit/tag, authorized target matrix, source/license/provenance evidence, requested release outputs and an explicit MicroG capability request. FSA should invoke BDFS only after repository admission and policy checks. BDFS should return a structured target-by-target result and evidence bundle for FSA to correlate. Repositories that are merely mirrored, synchronized or OTA consumers are not automatically admitted as MicroG build inputs.

## Capability resolution model

Every request resolves to a target descriptor with at least:

- stable target/project ID and source repository/revision (immutable commit);
- host OS, distribution, release, architecture and image/container/VM/device form;
- target environment and userspace IDs plus their authoritative owning engines;
- Android API/runtime capability: native Android, Android container/VM/compatibility runtime, qualified alternative adapter, or absent;
- MicroG component/API requirements and optional components;
- packaging and activation capabilities of the target;
- trust, signature, provenance, licensing and policy constraints.

The resolver returns one explicit status:

| Status | Meaning | Release behavior |
| --- | --- | --- |
| `supported` | A tested Android runtime or qualified adapter exposes the required APIs and lifecycle hooks | May proceed through gated build, verification and packaging |
| `partial` | Only a declared subset of MicroG APIs/components is qualified | Publish only the qualified subset with limitations |
| `adapter-required` | The OS could host the capability, but no maintained adapter is registered | Stop before build/publication; emit adapter contract |
| `unsupported` | No compatible runtime/API implementation is available | Preserve normal target release; omit MicroG |
| `blocked` | Policy, provenance, signature, license or security gate failed | Fail closed; do not promote artifacts |

Compatibility is determined per target and component, not by OS name alone. Architecture, runtime version, Android API level, service permissions, IPC, signing model and lifecycle support all matter.

The first executable contract slice is `schemas/bdfs/microg-platform-target.schema.json` with `scripts/bdfs-microg-capability.py`. It accepts an explicit host/runtime/API declaration and four admission-policy booleans. It never probes a host or assumes compatibility from the OS name. Its statuses are fail-closed: failed provenance/license/security/source gates yield `blocked`; absent or unqualified runtime yields `adapter-required`; missing required APIs yields `partial`; and only a declared qualified runtime exposing every requested API yields `supported` (declared-only, still awaiting independent evidence). Every result remains `plan_only=true` and `executable=false`. The example is illustrative and is not evidence that Waydroid or Debian has been qualified by this repository.

## Execution and ownership flow

1. FSA release pipeline identifies the Git project, immutable source revision, release intent and authorized target matrix. It passes a normalized, evidence-bearing request to BDFS; FSA remains the orchestrator, not the MicroG builder.
2. BDFS resolves the target's integration, environment and userspace descriptors and asks their authoritative engines for supported capability information through published interfaces.
3. MicroG capability resolution selects only compatible components/adapters and emits a deterministic plan. Missing interfaces or capabilities are a hard stop, not an invitation to guess.
4. BDFS build/composition produces target-specific artifacts where permitted. Each artifact carries source commit, build recipe/toolchain, target identity, digest, signer identity, license/provenance and verification evidence.
5. BDFS verification qualifies the artifact. Only verified immutable artifacts may be promoted into the DwarFS lower layer; mutable configuration/state belongs in the Btrfs upper layer.
6. KPort consumes verified artifacts and publishes package metadata/delivery formats appropriate to the target. APK is one Android-specific format, not the universal MicroG package format.
7. The downstream OS/ROM/runtime adapter owns activation, permissions, service lifecycle and acceptance testing. FSA correlates release evidence and status across source, build, package and deployment stages.

## Stack contract

- BDFS MicroG engine: target capability discovery, compatibility resolution, component planning, build integration, provenance, verification and blended-namespace composition.
- BDFS integration/environment/userspace engines: authoritative OS/runtime discovery and lifecycle; MicroG uses documented APIs rather than directly mutating their directories.
- FSA: repository admission, source pinning, authorization, release orchestration, evidence normalization/correlation and release status.
- KPort: target-appropriate package metadata and distribution; no assumption that every target uses APK.
- KDE Neon Editions: one downstream consumer/profile where relevant; it does not define the global MicroG target matrix.
- OS/ROM/runtime adapters: platform-specific activation, service permissions, IPC and acceptance tests.

## Security and release gates

- Pin every source to an immutable commit; verify licenses and upstream provenance.
- Never fetch or execute untrusted project code as part of discovery.
- No implicit root, bootloader, keystore, TEE, signing-key or device access.
- No SafetyNet, Play Integrity or hardware-attestation bypass.
- Do not claim support without component-level API compatibility and target-specific tests.
- Fail closed on missing engine interfaces, signatures, provenance, policy, or evidence.
- Keep discovery/planning read-only. Build, signing, publication, namespace promotion and device activation are separate explicitly authorized stages.
- Never put unverified artifacts in the read-only DwarFS lower layer.

## Current implementation boundary

The existing PR's Android target, namespace and environment/userspace descriptors are the first concrete adapter/consumer of this broader capability model. They remain contract/planning work. The currently published BDFS tree exposes userspace CLI/daemon blend operations and environment workspace code, but this change has not established a public MicroG-facing lifecycle API for all those subsystems. Until those authoritative interfaces are identified and documented, the engine must emit a plan or a blocked status rather than invoke guessed engine IDs or mutate target directories.

The KPort APK package-set and KDE Android companion profile are downstream Android-specific consumers. They must not be mistaken for the full platform-agnostic capability. Future non-Android package formats and adapters should be added only when a compatible Android runtime/API host and verified artifacts exist for that target.
