# BDFS vendor, userspace, and environment integration contract

> Status: proposal / design contract. This document does not authorize upstream replacement, package publication, privileged execution, signing, deployment, or host installation.

Related tracking:
- BDFS issue #149 — source, package, and environment contract for FSA repository packaging
- BDFS issue #152 — vendor, userspace, and environment integration contracts
- FSA issue #1197 — BDFS repository packaging engine
- FSA issue #1199 — vendor → userspace → environment orchestration

## 1. Purpose

BDFS should treat `vendor/`, `userspace/`, and `environments/` as a single, traceable composition pipeline:

```text
pinned upstream/vendor inputs
          |
          v
BDFS userspace components and target payloads
          |
          v
immutable package/component manifests
          |
          v
environment composition and validation
          |
          v
workspace, rootfs, container, VM, or image output
```

The directories retain distinct ownership. They are connected by versioned manifests and explicit dependency edges, not by implicit directory scanning or executing arbitrary scripts.

## 2. Ownership boundaries

| Area | BDFS authority | FSA integration role |
| --- | --- | --- |
| Vendor inputs | accepted component identity, license policy, patch policy, supported vendoring mode | forge discovery, immutable source acquisition, provenance, update proposals |
| Userspace | target profiles, build/install semantics, package metadata and ABI compatibility | build orchestration, toolchain selection from approved profiles, CI evidence |
| Environments | environment schema, runtime policy, lifecycle, mounts/capabilities, output formats | dependency planning, staged builds, test orchestration and evidence |
| Packages | canonical layout, recipe schema, package identity and resolution | pinned source-to-package orchestration using the BDFS contract |

FSA must not create a competing package manager or override BDFS runtime policy.

## 3. `vendor/`: upstream component intake

Every managed component should eventually have a manifest containing:

- stable component ID and human-readable name;
- canonical upstream URL and forge/provider;
- acquisition mode: Git submodule, subtree, source archive, package dependency, or maintained fork;
- immutable commit or content digest (mutable branches/tags may be recorded as discovery hints only);
- SPDX license expression, copyright/notice locations, and redistribution review state;
- local patch list with patch digests and rationale;
- supported targets, build system, dependencies, and owning BDFS subsystem;
- last audit/update evidence and security status.

A directory named `vendor/` is not proof that its contents are submodules. Inspect Git mode, `.gitmodules`, manifests, and history before modifying any component. Do not silently change acquisition mode or overwrite local patches with upstream content.

Vendor source is data, not authority. A component's build scripts must run only in an isolated, least-privileged build context after policy and path validation.

## 4. `userspace/`: native tools and target userspace payloads

The current CMake project is a native BDFS userspace build: it has separate CLI and daemon targets, optional tests and sanitizers, and an opt-in GitLab-enhanced integration. Preserve that structure while introducing explicit target profiles.

A target profile should identify at least:

- OS/distribution and release;
- architecture, ABI, libc, and toolchain;
- package ecosystem and package architecture;
- init/service integration expectations;
- enabled BDFS features and optional integrations;
- build dependencies versus runtime dependencies;
- test requirements and supported evidence level.

Build outputs should be staged into a declared destination root and described by immutable package manifests. Service units, configuration, man pages, and binaries should be installed by explicit package rules. Cross-builds must not accidentally execute target binaries on the build host.

The existing CMake `BUILD_GITLAB_ENHANCED` option should remain opt-in until its dependencies and target compatibility are represented in the profile. Missing optional toolchains should be reported clearly rather than silently changing the requested feature set.

## 5. `environments/`: composition and lifecycle

Treat the existing `workspace/` and `supervisor/` trees as distinct environment classes:

- **Workspace**: development/build/test tools, source mounts, declared network access, user identity, resource limits, and cleanup behavior.
- **Supervisor**: process/service supervision, health reporting, lifecycle orchestration, and declared package/runtime dependencies.

Potential later profile families include minimal/headless, desktop, cloud/server, CI/runner, image assembly, and cross-build environments. These are candidate profiles, not claims that all are currently implemented.

An environment manifest should resolve immutable package/component identities and declare:

- target OS, architecture, ABI, and filesystem/backend requirements;
- exact package/component digests and dependency closure;
- resource limits, user/group identity, mounts, devices, and capabilities;
- network policy and permitted registries/remotes;
- service startup order, health checks, lifecycle hooks, and teardown;
- secret references (never secret values) and explicit runtime authorization;
- export format and validation evidence.

Host mounts, privileged capabilities, device access, and runtime secrets must be denied by default and require a separate policy decision.

## 6. Cross-directory dependency and provenance model

The intended direction is:

1. `vendor/` provides pinned, license-reviewed component inputs.
2. `userspace/` consumes declared inputs and emits packages or staged rootfs payloads.
3. `environments/` consumes immutable package manifests and compatible runtime inputs.
4. FSA orchestrates acquisition/build/test jobs and returns evidence through the existing BDFS adapter.

Each manifest should include a schema version, stable ID, source revision/digest, license, dependencies, target compatibility, build/install contract, and evidence references.

The resolver must be deterministic and reject:
- dependency cycles or ambiguous duplicate identities;
- mutable source refs at execution time;
- incompatible architecture, ABI, libc, or package ecosystem;
- undeclared inputs/outputs and package digest mismatches;
- path traversal, unsafe symlink escapes, and archive extraction escapes;
- unknown license or redistribution state where policy requires approval;
- unsupported build/runtime capabilities.

A complete provenance chain should link upstream source → local patches → userspace build → package artifact → environment composition → verification result.

## 7. Evidence levels

Do not collapse different forms of success into a single green status:

- **Discovered**: source/component identity observed.
- **Pinned**: immutable revision and digest recorded.
- **Validated**: manifest, license, paths, and dependencies passed checks.
- **Built**: declared build completed.
- **Packaged**: package metadata and artifact digest verified.
- **Installed**: package installed into a disposable target root/environment.
- **Runtime-tested**: declared health checks and functional tests passed.
- **Hardware-tested**: tests passed on identified hardware.

Each level should retain target, toolchain, runner, logs, and timestamp evidence.

## 8. Safe implementation sequence

1. Inventory actual Git tracking modes, upstreams, licenses, local patches, and existing tests.
2. Agree versioned schemas for vendor components, userspace targets, package manifests, and environments.
3. Add offline validators and deterministic dependency-plan fixtures.
4. Connect vendor inventory to CMake/userspace build inputs without changing current default build behavior.
5. Emit package manifests and validate install staging roots.
6. Resolve those packages into disposable workspace/supervisor fixtures.
7. Integrate FSA orchestration through the BDFS-owned interfaces.
8. Run end-to-end fixture tests before considering production publication or deployment.

## 9. Non-goals and safety gates

This contract does not enable automatic upstream updates, vendor replacement, protected branch writes, mirror propagation, arbitrary privileged recipe execution, package publication, release signing, deployment, or host installation. Each remains a separate, explicitly authorized operation.

The existing DwarFS release-asset compression flow remains separate from source acquisition, userspace package construction, and environment composition.
