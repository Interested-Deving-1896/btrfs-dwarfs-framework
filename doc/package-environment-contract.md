# BDFS Package and Environment Contract

**Contract version:** 1.0.0  
**Status:** Initial schema contract; implementation and runtime support are not implied.

This contract is the BDFS-owned interface for package recipes, immutable build manifests, and environment dependency declarations. It is intended to be consumed by Fork-Sync-All (FSA) and other orchestrators without giving them ownership of BDFS package semantics.

## Ownership boundary

| Concern | Owner |
|---|---|
| Forge discovery, source acquisition, immutable commit pinning, orchestration and CI evidence | FSA |
| Recipe schema, package identity, canonical package layout, environment dependency semantics, filesystem/runtime policy | BDFS |
| Catalog presentation, release discovery, download UX and optional artifact metadata display | GitHub-Store |
| Signing authority and release promotion | Explicitly configured release owner; never inferred from a successful build |

A valid recipe is declarative input, not execution authorization. Build steps are untrusted code and must run in a disposable, least-privileged, resource-bounded sandbox. Build credentials are absent by default. Network access is denied unless a separately reviewed recipe policy grants it.

## Contract files

- [Package recipe schema](../contracts/package-recipe.schema.json): package identity, pinned source, build declaration, target matrix, output declaration and sandbox limits.
- [Package manifest schema](../contracts/package-manifest.schema.json): immutable output digests, toolchain identity, SBOM/signature references and evidence levels.
- [Environment dependency schema](../contracts/environment-dependency.schema.json): package name/version plus immutable manifest digest and target compatibility.
- [Example recipe](../contracts/examples/hello-world.recipe.json).
- [Example environment dependencies](../contracts/examples/environment-dependencies.json).

All schemas use JSON Schema Draft 2020-12 and reject undeclared properties at contract boundaries. Schema validation is necessary but not sufficient: consumers must additionally validate path containment, symlinks, archive extraction, license policy, dependency closure, target compatibility and artifact digests.

## Canonical data separation

The repository's existing `src/` tree contains BDFS application and tooling source. It is not a generic third-party repository cache. Existing `packaging/` assets for Eggs-AI remain owned by that component and are not moved by this contract.

The runtime data root is operator-configured (for example `/var/lib/bdfs`) and must keep these namespaces separate:

- `sources/repositories/<forge>/<owner>/<repo>/<commit>/` — immutable source checkout cache.
- `recipes/<ecosystem>/<name>/<version>/<recipe-digest>.json` — validated declarative recipe snapshots.
- `packages/<ecosystem>/<architecture>/<name>/<version>/<artifact-digest>/` — immutable package outputs and their manifest.
- `environments/<environment>/<version>/dependencies.json` — versioned environment dependency declarations.
- `state/` — mutable runtime state, never mixed with source or package payloads.

These are contract paths, not a requirement to commit build products into Git. Existing BDFS workspace/export APIs and DwarFS release-asset compression remain separate.

## Required lifecycle

1. Resolve a repository ref to a full immutable commit SHA and record the forge URL, ref, license evidence and pinned submodule commits.
2. Select an explicit BDFS recipe. Unknown repository types or missing recipes are reported as unsupported; no heuristic package build is attempted.
3. Validate recipe schema, source identity, paths, symlinks, declared dependencies, license policy, target matrix and sandbox limits.
4. Build in a disposable environment with a read-only source tree, bounded resources and no credentials by default.
5. Store outputs under digest-addressed immutable paths. Existing package/version records are never silently overwritten.
6. Emit a package manifest binding source commit, recipe digest, builder/toolchain, target, artifact digests, SBOM/license notices and evidence.
7. Resolve environment dependencies by exact package version and manifest digest. Floating branches and tags are not valid environment dependencies.
8. Report build, install, runtime and hardware evidence separately. A successful build is not evidence of installation, runtime or hardware compatibility.

## Safety and promotion rules

- No host installation, privileged recipe execution, signing, public release, mirror propagation, deployment or environment activation is authorized by schema validity.
- Recipe build steps must not write outside the disposable build root and declared output root.
- Reject path traversal, absolute output paths, symlink escapes, duplicate immutable identities and unpinned source dependencies.
- Preserve license/attribution notices and distinguish unknown license status from a permissive license.
- Promotion is a separate, reviewable action that consumes a verified manifest and explicit policy decision.
- Unsupported OS/architecture/ABI combinations remain unsupported; never infer support from a package filename.

## FSA and GitHub-Store integration

FSA issue [#1197](https://github.com/Interested-Deving-1896/fork-sync-all/issues/1197) tracks the provider-neutral repository packaging/orchestration engine. BDFS issue [#149](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/149) tracks ownership of this contract.

GitHub-Store currently discovers public GitHub release assets with platform-specific installer handling. A BDFS `.dwarfs` image is not an Android, Windows, macOS or Linux package-manager installer. It must not be passed to the existing installer path. The first safe integration is optional release metadata and a clearly labelled download-only artifact; BDFS-aware verification/mounting requires a separate client capability and explicit privilege boundary.

## Validation

The schemas and examples are intended for JSON Schema Draft 2020-12 validators. Validate them in CI and keep the fixtures synthetic. Do not run privileged Btrfs/FUSE operations or build third-party source as part of schema validation.


## Full BDFS versus reduced FUSE runtime

The package manifest must not conflate a full BDFS distribution with a reduced userspace/FUSE runtime or a downloadable filesystem image.

The current full framework combines a Linux kernel module and BDFS blend VFS interface, Btrfs subvolume/snapshot operations, the userspace daemon and CLI, DwarFS FUSE mounting, and optional fuse-overlayfs. These are distinct capabilities and dependencies.

Use one explicit distribution profile for each output:

| Profile | Meaning | Explicit exclusions |
|---|---|---|
| full-linux | Complete BDFS userspace plus supported kernel-module/Btrfs integration for a qualified Linux kernel/distribution | Unsupported kernel/ABI combinations |
| userspace-fuse | Reduced userspace tools and DwarFS FUSE access where host FUSE APIs permit | Btrfs snapshots/subvolumes, BDFS blend kernel filesystem, kernel ioctls/netlink |
| artifact-only | Verified DwarFS/rootfs/workspace/source artifact for download/import | No promise of local mount, install or execution |

Native package formats describe the installer/container used to deliver a build; they do not define BDFS feature parity. DEB/RPM may be candidates for full Linux packaging after kernel/module qualification. AppImage may carry userspace but must not claim kernel-module installation. Android APK, Windows EXE/MSI and macOS DMG/PKG require separate platform-specific ports or reduced variants and must be reported experimental/unsupported until their host filesystem, privilege, ABI, installer and runtime constraints are tested.

The manifest should record distribution profile, feature set, omitted features, privilege model, kernel-module requirements/ABI, filesystem capabilities, target OS/distribution/release, architecture/ABI/libc/runtime, native package backend, artifact digest and independent build/install/mount/runtime/hardware evidence.

A DwarFS image (.dwarfs) remains a BDFS filesystem artifact, not an APK/EXE/MSI/DMG/PKG/DEB/RPM/AppImage installer. A FUSE-capable reduced runtime may mount that image only where the host FUSE API and privileges permit; it does not recreate the full BDFS framework.


The package-manifest schema exposes optional fields for this distinction: manifest-level distribution_profile, feature_set and omitted_features; artifact-level artifact_kind, target_os, distribution, distribution_release, libc, runtime, package_backend, feature_set and omitted_features. These fields are descriptive metadata. They do not imply that a package format, kernel module, FUSE mount, or target platform has passed build or runtime qualification.

The optional runtime_profile object records privilege_model, kernel_module requirements, filesystem_capabilities and mount_requirements. Each artifact may also declare package_format separately from its broader artifact_kind and legacy format field. The APK family is deliberately split into two non-interchangeable identifiers: `alpine-apk` (Alpine Linux's `apk` package-manager format, with Alpine/musl repository and dependency semantics) and `android-apk` (AOSP/Android application packages, with application IDs, manifests, SDK levels, signing certificates and Android ABI semantics). Both require an explicit `package_ecosystem` discriminator; an ambiguous `apk` value is invalid. Chimera Linux APKv3, if supported in future, remains a third distinct ecosystem. The other native installer identifiers are exe, msi, dmg, pkg, deb, rpm and appimage; these values identify formats only and do not certify compatibility or installability.

A Progressive Web App is not a native package format. Represent its immutable web-app payload as `artifact_kind: web-app` and omit `package_format`; consume the BDFS Web Platform/PWA capability contract (BDFS issue #89) for manifest, service-worker, offline, browser-runtime, permission and installability semantics. Do not infer offline support from a service-worker file or installability from a manifest alone. FSA catalog records and KDE Union may project that evidence, while browser-mediated installation remains a user-initiated runtime action.


## KPort to BDFS Store handoff (v1)

The optional `contracts/bdfs-store-handoff.schema.json` defines a declarative handoff envelope for a KPort-produced native package entering BDFS Store. It composes the existing immutable package-manifest contract; it does not create a second package registry or transfer package-generation ownership to BDFS.

The envelope binds:
- producer identity, KPort recipe digest and build identifier;
- BDFS Store as the consumer and immutable content-addressed ingestion mode;
- the exact OS, distribution/release, architecture, ABI and libc target tuple;
- the complete package manifest and its SHA-256 over canonical JSON (UTF-8, sorted object keys, compact separators);
- one selected artifact path, format, architecture/ABI, byte size and SHA-256.

The consumer must independently recompute the manifest digest, hash the received artifact bytes, verify byte size, and compare the artifact and target tuple against exactly one artifact entry in the manifest. Producer-supplied digest strings are claims to check, not attestations. The envelope is deliberately required to state `verification.status: not-yet-verified`; a valid schema or synthetic fixture cannot claim BDFS receipt or verification.

The fixture-backed validator checks a positive Debian package handoff and rejects a tampered manifest digest, an artifact digest not bound to the manifest, a target architecture mismatch, and a producer/manifest recipe digest mismatch. It uses only synthetic data and performs no network access, package build, Store write, installation, signing or publication.

Ownership remains:
- KPort: recipe execution, native package generation and package-manager semantics.
- BDFS: immutable artifact identity, content verification, storage lifecycle and filesystem semantics.
- FSA: orchestration, workflow evidence and policy-gated promotion.

This is contract-level conformance only. It does not prove that a KPort package was actually built, that the referenced artifact bytes exist, that the Store accepted the artifact, or that the package can be installed or run on the target.


## Read-only BDFS Store ingestion planner

`scripts/plan-bdfs-store-ingestion.py` consumes a handoff JSON document and a caller-supplied artifact root. It validates the handoff and embedded manifest schemas, recomputes the canonical manifest digest, checks the producer/manifest recipe binding, requires exactly one matching manifest artifact, compares the complete target tuple, and hashes the actual artifact bytes while checking their size.

The planner rejects absolute/traversal paths, Windows separators, symlinked path components and paths resolving outside the supplied root. It reads the artifact only; it does not create or modify Store state. A successful report is labelled `verified-for-planning` and explicitly records that no Store write, installation, activation, signature or attestation occurred. It does not change the producer envelope's `not-yet-verified` status and does not establish Store receipt or package/runtime qualification.

Run the synthetic regression suite with:

```sh
python3 -m pip install "jsonschema==4.23.0"
python3 scripts/plan-bdfs-store-ingestion.py --self-test
```

The tests use a temporary directory and synthetic bytes, covering a positive read-only plan, missing artifact, incorrect byte digest, incorrect byte size, manifest digest tampering, target mismatch, path traversal and symlink rejection. A real handoff can be evaluated without writing state by running:

```sh
python3 scripts/plan-bdfs-store-ingestion.py --handoff path/to/handoff.json --artifact-root /trusted/received-artifacts
```

The artifact root must be selected by the caller and should contain only the received handoff payloads. The CLI emits a JSON plan to stdout; it has no Store credentials or write interface. Actual immutable ingestion remains a separate, explicitly authorized and independently reviewed operation.
