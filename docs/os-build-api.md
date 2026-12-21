# BDFS OS Build API

Status: proposed versioned contract; not yet implemented by a runnable
`bdfs-os` service. The schemas and adapter protocol must be accepted by BDFS
before a consumer may claim a working OS build integration.

## Goals

- One provider-neutral request/result envelope for all operating-system
  family builds.
- Family-specific target payloads and backend implementations.
- Immutable source, toolchain, recipe, target, and output identity.
- Distinct planning, build, package, and qualification evidence.
- A stable consumer boundary for FSA, Gkilinux, Waydroid Toolkit, Incus/KIM,
  and future OS-family consumers.

This API is not a generic shell runner. Callers select a declared family and
target; they do not submit shell fragments, arbitrary executable paths,
unreviewed recipes, or ambient credentials.

## Executable and transport

The dedicated executable is `bdfs-os`; the existing `bdfs` CLI remains
reserved for BTRFS/DwarFS filesystem operations and `eggs-ai` remains a
separate Penguins-Eggs AI assistant.

The initial consumer transport is:

```text
bdfs-os build <family> --request-stdin
```

- One UTF-8 JSON request is read from stdin.
- One machine-readable result/manifest is written to stdout.
- Human-readable progress and diagnostics are written to stderr.
- Non-zero exit status means the request failed, was blocked, or could not
  produce a valid result.
- No shell parsing, caller-provided command arrays, implicit package installs,
  or automatic engine substitution.
- The service must reject unsupported protocol versions and unknown fields.

The Waydroid Toolkit currently uses the family profile
`bdfs.android-build.v1`. This is the first consumer-specific protocol profile;
it is not the common API's implementation. The common envelope and Android
profile must be reconciled before changing the wire format in the toolkit.

## Ownership and family mapping

| Family | Backend owner | Initial target fields | Current state |
|---|---|---|---|
| Linux distribution | BDFS | distro, release, profile, architecture, package snapshot, init/service model | Existing #29/#102 work; #169 is compile-matrix evidence only |
| Android/AOSP | BDFS; target policy from Gkilinux | target/product, variant, architecture, immutable manifest/source lock, kernel/GKI and toolchain identity | Contract/consumer adapter only; backend unimplemented |
| Gentoo | BDFS | release/profile, architecture, Portage repository snapshot, USE/profile and toolchain | Planned |
| ChromiumOS | BDFS | board, release/milestone, architecture, manifest revision, toolchain and image type | Planned |

Family-specific source authorities and licensing remain independent. A family
must not infer support from another family's build.

## Request lifecycle

A request passes through these stages:

1. Validate protocol, family, target, and caller request identity.
2. Resolve the target against BDFS-owned profiles and policy.
3. Resolve authoritative source manifests and immutable revisions.
4. Validate source license/provenance and required toolchain/ABI.
5. Produce a deterministic plan or execute an explicitly authorized build.
6. Verify declared outputs and compute cryptographic digests.
7. Emit a result manifest with provenance and evidence references.
8. Record target-specific qualification independently from build completion.

A request is not authorization. Any execution that can consume resources,
access networks, write artifacts, sign, publish, or alter a target must pass
the appropriate BDFS/FSA policy and authorization boundary first. Signing,
publication, deployment, device flashing, bootloader/NVRAM writes, and
mirror propagation are separate operations and are not implied by `build`.

## Result semantics

The common result must distinguish at least:

- `planned`: deterministic plan produced; no build was executed.
- `succeeded`: the requested build operation completed and declared outputs
  were independently verified.
- `failed`: execution occurred and failed.
- `blocked`: policy, source, target, toolchain, or authorization gate denied
  execution.
- `unavailable`: a required backend, runner, source, toolchain, or target
  capability is unavailable.
- `partial`: some stages completed but the requested evidence set is
  incomplete.

The result must not collapse compile, rootfs, package, kernel, boot-image,
install, runtime, and device qualification into one boolean. Each evidence
record must identify its stage, target tuple, source revision, toolchain,
recipe, run identity, outcome, and artifact digests where applicable. Skipped
or unavailable checks never count as passes.

## Linux distribution backend mapping

The Linux distribution backend is the first backend to be reconciled with
this API:

- BDFS #29 supplies Debian/Devuan/Ubuntu release, architecture, source and
  distro-adapter requirements.
- BDFS #67 supplies the three independent profile classes:
  `headless-minimal`, `desktop-kde`, and `cloud-server`.
- BDFS #102 supplies the Linux userspace/environment pipeline and staged
  artifact lifecycle.
- BDFS PR #169 supplies the existing nine-target compile matrix for the BDFS
  daemon and CLI. It does not build a distro rootfs or qualify package/profile
  combinations.
- BDFS #154 supplies the wider subsystem integration audit.
- FSA #1197/#1199 own orchestration and integration around BDFS; FSA #1220
  supplies read-only repository classification/planning only.

The backend should first stabilize the existing Debian/Devuan/Ubuntu code and
workflow, then add rootfs/profile build stages with independent evidence.
Do not create a second distro matrix or rename the existing compile matrix
as a rootfs build.

## Android consumer mapping

Gkilinux owns source/target inventory, GKI base/overlay contracts, and
qualification policy. BDFS owns the Android build executor. The Waydroid
Toolkit owns the Incus/Waydroid runtime and consumes the Android image
manifest. Upstream AOSP and downstream projects remain authoritative for
their own source manifests.

The current Toolkit profile `bdfs.android-build.v1` uses
`bdfs-os build android --request-stdin`, JSON on stdin, JSON manifest on
stdout, and logs on stderr. BDFS must implement and test the corresponding
backend before this consumer can run an actual source build.

## Non-goals

- No generic command/shell execution API.
- No implicit source checkout from mutable branches.
- No arbitrary recipe execution with privileged credentials.
- No automatic package installation on the host.
- No implicit signing, publishing, mirroring, deployment, device flashing,
  bootloader/NVRAM mutation, or production activation.
- No claim that all listed families/releases/architectures are implemented
  or qualified.

## Delivery order

1. Reconcile the live BDFS #29/#102 source and PR #169 build workflow.
2. Freeze the common request/result schemas and fixture tests.
3. Add a Debian-family adapter that wraps/reuses the existing implementation
   rather than replacing it.
4. Connect the Toolkit Android profile only after the service implements its
   declared contract.
5. Add Gentoo and ChromiumOS adapters only after source, toolchain, licensing,
   and target evidence are independently reviewed.
6. Connect FSA orchestration through its existing adapter and #1011
   authorization gate; no competing builder or authorization plane.


## ChromiumOS family request mapping

The ChromiumOS family request must use a target tuple that includes at least:

- upstream ChromiumOS manifest repository and immutable manifest commit;
- release branch and resolved immutable commit;
- board (for example `reven`), architecture, profile and stage3/image type;
- kernel and toolchain revisions;
- pinned `chromiumos-stage3` recipe commit and patch-set digest;
- declared upstream project revisions, license inventory and network inputs;
- resource/time limits and isolated workspace policy.

The current `chromiumos-stage3/build.sh` uses a moving release selector and
dynamic upstream resolution. Until those values are locked and emitted in
the build manifest, its output is a development artifact and must not be
represented as reproducible or qualified. The current workflow's `reven`
board path does not qualify other boards.

## Incus image delivery and IES integration

The build API ends at verified build artifacts and their provenance manifest.
It does not expose an implicit publish operation.

IES consumes BDFS build manifests to run cross-component compatibility and
integration qualification. It correlates the exact BDFS backend/recipe,
toolkit, image-server and Incus versions and records test evidence.

incus-image-server is a separate downstream image-ingestion and serving
service. Its adapter should accept only an explicitly approved artifact
reference plus a validated image metadata/profile request. It may wrap or
transform a build artifact into an Incus image representation, but must
record input/output digests and transformation identity. It must not silently
rebuild the OS or mutate the source artifact.

The delivery API should be a separately versioned interface with explicit
operations such as validate, ingest, and publish. `publish` must require a
separate authorization and environment policy; mirror replication and
release promotion remain separate again. No build request may trigger these
operations implicitly.

IES and the image server therefore integrate with the OS-build pipeline as
qualification and delivery consumers, not as alternate OS build engines.

## Linux distribution foundation adapter mapping

The four candidate projects integrate through distinct family-pipeline
interfaces. The BDFS common request must identify the requested operation and
artifact class; consumers must not pass arbitrary commands or host paths.

| Project | BDFS operation family | Required request identity | Result class |
|---|---|---|---|
| linux-distro-stage3 | distro rootfs bootstrap | distro, release, architecture, profile, recipe commit, distro bootstrap inputs, toolchain, network policy | stage3/rootfs archive + digest + manifest |
| linux-distro-prefix | optional Gentoo Prefix stage | exact stage3 artifact digest, distro/release/architecture, Prefix recipe commit, bootstrap script digest, Portage snapshot and toolchain | Prefix environment archive + digest + manifest |
| linux-distro-recovery | recovery media composition | input rootfs/kernel digests, recovery target, boot mode, builder revision, package set, signing mode | ISO/UKI/disk image + digest + recovery qualification |
| linux-over-the-air | release update delivery | qualified release artifact digest, channel, version/rollback metadata, update metadata schema and signing identity reference | OTA metadata/package/channel record + delivery evidence |

These are proposed adapter mappings, not implemented API operations.

### Stage3 request and isolation requirements

The stage3 adapter must accept only a validated distro/release/architecture
tuple and a pinned recipe/source lock. Its current script requires root and
performs host-affecting operations including QEMU package installation,
binfmt registration and bind mounts of host pseudo-filesystems. Therefore
BDFS must execute it in a disposable, isolated worker with a private
workspace, bounded resources, explicit network allowlists, no ambient host
credentials and guaranteed mount cleanup. A request must never choose an
arbitrary ROOTFS path or execute arbitrary shell content.

The adapter must validate the output path and expected artifact type, compute
the output digest itself, retain the stage3 script/recipe revision and source
lock, and return a manifest. The script's SHA-256 sidecar is useful evidence
but must not be trusted as the only integrity check.

### Prefix request requirements

Prefix requests must reference an existing verified stage3 artifact by
content digest rather than resolve a mutable latest release. The result must
record the exact stage3 input, Prefix script revision, Gentoo bootstrap
script digest, repository snapshot, patches, architecture and toolchain.
Prefix output is a distinct artifact class and must not be advertised as a
standalone distribution image unless a separate profile explicitly composes
and qualifies it.

### Recovery request requirements

Recovery requests consume explicitly identified and verified rootfs/kernel
inputs. Recovery ISO, UKI, disk image and filesystem repair are different
operations and require different target profiles and tests. The API must
distinguish unsigned, signed and verified-boot outputs. Private signing
material must not be included in build requests or exposed to ordinary
workers; signing requires a separate controlled service and authorization.
Disk repair, partition resizing, boot-entry changes and installed-system
recovery are runtime operations and are not build API operations.

### OTA request requirements

OTA is a release-delivery operation, not a build operation. It must consume
a qualified immutable artifact and authenticated release metadata. Channel
publication and device update initiation are not implicit consequences of
build completion. The OTA contract must explicitly model version monotonicity,
anti-replay, rollback policy, atomic update behavior, bootloader handoff,
failure recovery, metadata authenticity and signing-key references. Any
publish/promote/rollout operation requires its own authorization and
environment gate.

### Common artifact provenance

For every adapter result, preserve:

- source repository and immutable commit/tag identity;
- recipe and adapter revisions;
- exact input artifact digests and output artifact digest(s);
- distro, release, architecture, profile, board and boot-mode fields where
  applicable;
- toolchain and build-environment identity;
- package/repository snapshot references and network input inventory;
- license/SBOM references, build logs and test evidence;
- explicit states for built, verified, qualified, signed, published,
  mirrored, installed, boot-tested and runtime-tested.

A successful build cannot imply a successful recovery boot, OTA rollout,
image publication, device installation or runtime test.


## Standalone Linux Distro Build Engine consumer

The distro-family orchestration implementation is being developed in
[Interested-Deving-1896/Linux-Distro-Build-Engine](https://github.com/Interested-Deving-1896/Linux-Distro-Build-Engine).
BDFS should expose its accepted common OS-build contract to that engine and
consume its structured result/manifest through a versioned adapter. The
standalone engine must not invent a competing BDFS protocol, and BDFS must
not duplicate the four upstream projects' build implementations.

The initial standalone repository scaffold records immutable source
baselines and adapter/security boundaries. The common request/result schema,
executable transport, adapter implementations, fixture tests and runtime
qualification remain implementation work; do not mark this integration as
operational until those pieces are accepted and tested.
