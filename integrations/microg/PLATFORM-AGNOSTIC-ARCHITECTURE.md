# Platform-agnostic MicroG capability architecture

## Goal

BDFS must expose MicroG as a reusable, **runtime-agnostic capability platform**, rather than treating it as an Android-ROM-only feature or merely supporting more Android runtimes. A target may enter through a BDFS integration, environment, userspace, build/release pipeline, or a Git project explicitly admitted by FSA.

The capability must be split conceptually into:
- a platform-neutral MicroG capability core (reusable service/domain logic and versioned contracts);
- platform ports for host facilities such as identity, permissions, storage, location, networking, scheduling, cryptography and lifecycle;
- explicit OS adapters implementing those ports;
- Android compatibility facades for Android framework/Play Services APIs and Android applications.

The Android adapter remains first-class. However, native MicroG capabilities must be usable on a host OS without booting a complete Android runtime when the relevant neutral implementation and native adapter exist. Android applications that require Android framework/Play Services APIs still need an Android-compatible API environment. Runtime/container/VM hosting is an optional compatibility route, not a prerequisite for every MicroG capability.

This is a target architecture, **not** a claim that current upstream GmsCore has already been refactored. The current Android implementation remains Android-bound until its dependencies are audited and individual modules are extracted and independently qualified. See the [GmsCore runtime-agnostic architecture proposal](https://github.com/Interested-Deving-1896/GmsCore/pull/1).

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

The current FSA `OTA Release` workflow is not, by itself, a general-purpose source-to-build release engine: it delivers configured OTA payloads to opted-in repositories listed in `config/ota-registry.yml`. Its current registry is empty on the inspected default branch. Therefore, the broader requirement—any Git project intentionally admitted through an FSA release pipeline—requires an explicit FSA→BDFS handoff/admission contract or an extension to the appropriate FSA release engine. It must not be implemented by treating every repository in the OTA registry as a MicroG build target or by silently changing OTA delivery semantics.

The handoff should carry repository identity, immutable commit/tag, authorized target matrix, source/license/provenance evidence, requested release outputs and an explicit MicroG capability request. FSA invokes BDFS only after repository admission and policy checks. BDFS returns structured target-by-target results and evidence for FSA to correlate. Mirrored, synchronized or OTA-consumer repositories are not automatically admitted as MicroG build inputs. See [FSA issue #1341](https://github.com/Interested-Deving-1896/fork-sync-all/issues/1341).

## Capability resolution model

Every request resolves against a target descriptor with at least:

- stable target/project ID and source repository/revision (immutable commit);
- host OS, distribution, release, architecture and image/container/VM/device form;
- target environment and userspace IDs plus their authoritative owning engines;
- required MicroG capabilities/components and API contracts;
- selected native platform adapter and its version/qualification evidence;
- optional Android compatibility runtime/API surface, when Android-facing APIs or Android apps are requested;
- packaging and activation capabilities of the target;
- trust, signature, provenance, licensing and policy constraints.

The resolver returns one explicit status:

| Status | Meaning | Release behavior |
| --- | --- | --- |
| `supported` | Required neutral capability implementation and native/Android adapter expose the requested contracts, and independent acceptance evidence exists for this exact target | May proceed through gated build, verification and packaging |
| `partial` | Only a declared subset of requested capabilities/APIs is implemented and qualified | Publish only the qualified subset with limitations |
| `adapter-required` | The target could host the capability, but a required platform adapter is missing or not yet qualified | Stop MicroG work before build/publication; emit adapter contract |
| `unsupported` | The requested capability cannot currently be provided on this target | Preserve normal target release; omit MicroG |
| `blocked` | Policy, provenance, signature, license or security gate failed | Fail closed; do not promote artifacts |

Compatibility is determined per target, component and API—not by OS name alone. Architecture, host facilities, permission model, IPC, signing model and lifecycle support matter. Android framework compatibility is a separate API surface and is not implied by native MicroG capability support.

The first executable contract slice is `schemas/bdfs/microg-platform-target.schema.json` with `scripts/bdfs-microg-capability.py`. It currently models explicit host/runtime/API declarations and admission gates in planning mode. It does not yet model or implement the full neutral-core/native-adapter architecture. It never probes a host or assumes compatibility from the OS name. Its outputs are planning-only and require independent evidence before any target is considered supported.

## Execution and ownership flow

1. FSA release pipeline identifies the Git project, immutable source revision, release intent and authorized target matrix. It passes a normalized, evidence-bearing request to BDFS; FSA remains the orchestrator, not the MicroG builder.
2. GmsCore supplies the neutral capability implementation/contracts plus the selected platform adapter. The Android adapter serves Android compatibility requests; a native adapter serves only the host capabilities it actually implements.
3. BDFS resolves the target's integration, environment and userspace descriptors through their authoritative published interfaces. Missing interfaces or capabilities are a hard stop, not an invitation to guess.
4. MicroG capability resolution selects only compatible components/adapters and emits a deterministic plan.
5. BDFS build/composition produces target-specific artifacts where permitted. Each artifact carries source commit, build recipe/toolchain, target identity, digest, signer identity, license/provenance and verification evidence.
6. BDFS verification qualifies the artifact. Only verified immutable artifacts may be promoted into the DwarFS lower layer; mutable configuration/state belongs in the Btrfs upper layer.
7. KPort consumes verified artifacts and publishes package metadata/delivery formats appropriate to the target. APK is one Android-specific format, not the universal MicroG package format.
8. The downstream OS adapter owns activation, permissions, service lifecycle and acceptance testing. Android runtime activation is needed only for Android-specific compatibility surfaces. FSA correlates evidence across source, build, package and deployment stages.

## Stack contract

- **GmsCore:** owns MicroG's reusable capability implementation, neutral contracts and platform adapters.
- **BDFS MicroG engine:** target capability discovery, compatibility resolution, component planning, build integration, provenance, verification and blended-namespace composition.
- **BDFS integration/environment/userspace engines:** authoritative OS/runtime discovery and lifecycle; MicroG uses documented APIs rather than directly mutating their directories.
- **FSA:** repository admission, source pinning, authorization, release orchestration, evidence normalization/correlation and release status.
- **KPort:** target-appropriate package metadata and distribution; no assumption that every target uses APK.
- **KDE Neon Editions:** one downstream consumer/profile where relevant; it does not define the global MicroG target matrix.
- **OS adapters:** platform-specific activation, service permissions, IPC and acceptance tests.

## Security and release gates

- Pin every source to an immutable commit; verify licenses and upstream provenance.
- Never fetch or execute untrusted project code as part of discovery.
- No implicit root, bootloader, keystore, TEE, signing-key or device access.
- No SafetyNet, Play Integrity or hardware-attestation bypass.
- Do not claim support without component-level API compatibility and target-specific tests.
- Fail closed on missing engine interfaces, signatures, provenance, policy or evidence.
- Keep discovery/planning read-only. Build, signing, publication, namespace promotion and device activation are separate explicitly authorized stages.
- Never put unverified artifacts in the read-only DwarFS lower layer.

## Current implementation boundary

The BDFS PR provides planning contracts, target resolution, namespace/environment/userspace descriptors and validation. It has not yet created a public MicroG-facing lifecycle API, extracted a platform-neutral GmsCore module, built a native OS adapter, or established target runtime acceptance. Until authoritative BDFS interfaces and a concrete GmsCore adapter exist, the engine must emit a plan or blocked/adapter-required result rather than invoke guessed engine IDs or mutate target directories.

The KPort APK package-set and KDE Android companion profile are downstream Android-specific consumers. They are not the full platform-agnostic capability. Future native package formats and adapters must be added only when the corresponding MicroG capability implementation, adapter, artifact provenance and target acceptance evidence exist.
