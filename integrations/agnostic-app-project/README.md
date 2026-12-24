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

## Untrusted-source build isolation gate

The existing BDFS Incus integration profile at `ci/incus-profile-bdfs.yaml` is
**not** an eligible execution boundary for upstream project builds: it enables
`security.privileged`, enables nesting, and passes the host `/dev` tree into
the container. Its associated runner documentation describes privileged
BTRFS/FUSE integration testing. Do not route ProjectCenter or any other
untrusted imported source through that profile.

A production build adapter must use a disposable VM boundary (for example, a
dedicated Incus VM backed by a separate guest kernel), not a privileged
container. The VM admission contract must require all of the following:

- no host `/dev`, host filesystem, container-runtime socket, CI control socket,
  credentials, signing keys or reusable runner token mounted into the guest;
- non-root build identity, bounded CPU/memory/disk/time, and automatic VM
  destruction after each job;
- deny-by-default egress during build/test; source and dependencies are
  acquired and verified before the isolated execution phase;
- immutable, digest-verified source/toolchain inputs and a separate writable
  scratch/output volume;
- a reviewed adapter allow-list; manifest values are data, never shell code;
- staged outputs quarantined until file-type, path, digest, license and
  provenance checks pass; no direct host installation or runtime activation.

The VM backend, guest image digest, policy profile and cleanup result must be
recorded in build provenance. If the required VM backend or policy cannot be
verified, the engine must stop at plan-only mode. The current privileged
runner is not a substitute, and this contract does not claim that a disposable
VM has already been provisioned.

## Backend implementation plan

See [DISPOSABLE-INCUS-VM-BACKEND-PLAN.md](DISPOSABLE-INCUS-VM-BACKEND-PLAN.md) for the phased host, broker, VM lifecycle, evidence, cleanup, and acceptance-gate design. It does not provision infrastructure or authorize execution.

## Disposable Incus VM admission contract

The plan-only validator at `integrations/agnostic-app-project/isolation.py`
checks a machine-readable policy before a future execution backend is eligible.
The example is `examples/agnostic-app-project/isolation-policy.json`.

This is an admission-policy declaration check, **not** a VM provisioner and
not evidence that the host enforces these controls. The emitted plan explicitly
sets `execution_performed` and `host_enforcement_verified` to false. A real
backend must separately prove Incus VM capability, guest/policy identity,
resource enforcement, absence of host mounts/devices/sockets/credentials,
deny-egress behavior, artifact quarantine and successful VM destruction.
Until that evidence is collected and independently reviewed, ProjectCenter
builds remain blocked at plan-only mode.

## Disposable Incus host capability evidence

The versioned structural contract is
`schemas/agnostic-app-project/v1/incus-host-capability-evidence.schema.json`.
The offline validator is `integrations/agnostic-app-project/host_evidence.py`,
with adversarial fixture tests in
`tests/contract/test_agnostic_app_project_host_evidence.py`.

This validator deliberately reports only structural validity. It does not
authenticate host identity, verify a signature, prove that observations were
made by a trusted host broker, or establish VM enforcement. Its result always
sets `host_identity_verified`, `signature_verified`,
`vm_capability_verified`, and `build_eligible` to false. Fixture evidence
must never be promoted to production evidence. A future trusted broker and
independent verifier must produce and authenticate real host observations
before any build admission can be considered.

## Quarantined artifact inventory policy

`integrations/agnostic-app-project/output_policy.py` performs an offline
post-extraction inventory check over a quarantined output directory. It rejects
symlinks, hard links, special files, non-directory roots, excessive file counts,
and per-file or aggregate size limits. The corresponding adversarial tests are
in `tests/contract/test_agnostic_app_project_output_policy.py`.

This is a defense-in-depth inventory check, **not** a secure archive extractor
or a race-free filesystem boundary. The extraction implementation must prevent
path traversal and link attacks before writing, use no-follow file operations,
and keep outputs on a dedicated quarantine filesystem. Its report explicitly
does not claim cryptographic attestation or execution eligibility.
