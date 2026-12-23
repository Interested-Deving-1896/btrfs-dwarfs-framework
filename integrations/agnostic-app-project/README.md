# Agnostic Application Project Engine — BDFS adapter

## Purpose

BDFS owns the portable project workspace and build-environment adapter. It discovers a project, validates its shared manifest, resolves a reproducible build environment, executes an allow-listed build-system adapter, records outputs and provenance, and exposes tested artifacts to BDFS runtime/image/rollback facilities.

## ProjectCenter upstream

The initial compatibility target is [Interested-Deving-1896/apps-projectcenter](https://github.com/Interested-Deving-1896/apps-projectcenter), branch `master`. The repository is a GNUstep IDE (ProjectCenter), with Objective-C sources, GNUmakefiles, Framework and Modules subprojects, project-type definitions, editor/parser/debugger modules and preferences. Its documented build prerequisite is GNUstep core; the upstream makefile uses GNUstep's common, aggregate and application make fragments.

The upstream identifies GPL-3.0 in `COPYING`. Keep its license and copyright notices intact. Do not copy or relicense upstream code into BDFS until source provenance and license checks are in place. Track it as a pinned submodule/import and apply BDFS adaptations in a separate overlay.

## Responsibilities

- Discover and classify GNUstep application, library, framework, tool and aggregate projects.
- Parse GNUmakefile declarations without executing them during discovery.
- Resolve GNUstep toolchain/runtime and declared dependencies inside a selected BDFS environment.
- Build in an isolated workspace using a named, reviewed adapter; no manifest-provided shell command execution.
- Capture logs, toolchain identity, target architecture, source revision, patches, outputs and SHA-256 digests.
- Run tests and package/install into a staged root; publish to a BDFS runtime only after validation.
- Support native and cross-build targets only when the toolchain and target ABI are available. Never claim runtime compatibility from successful compilation alone.

## Initial adapter contract

1. `discover`: enumerate project files and report a non-mutating project model.
2. `validate`: validate manifest, license, dependency and source-pin contracts.
3. `configure`: create an isolated environment and resolve GNUstep build tools.
4. `build`: invoke the registered GNUstep Make adapter.
5. `test`: run project-provided tests and report unsupported tests explicitly.
6. `stage`: install into a temporary DESTDIR or equivalent staging root.
7. `attest`: emit machine-readable build provenance and artifact digests.

## Safety and portability

No privileged host installation, arbitrary project hooks, network fetch during build, or runtime activation by default. Dependencies must be declared and pinned by the environment lock. Cross-architecture builds are opt-in and require a matching toolchain/sysroot; runtime tests require native hardware or a declared emulator. Preserve upstream source separately from BDFS-owned patches.

## Shared contract

The canonical manifest schema is `schemas/agnostic-app-project/v1/project.schema.json`. KPort consumes the same manifest for package generation; FSA manages source pins, validation and promotion workflows. Keep the schema backwards-compatible through versioned paths and contract tests.
