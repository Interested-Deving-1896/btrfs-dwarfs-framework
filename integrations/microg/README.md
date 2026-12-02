# MicroG Platform Capability Integration

BDFS capability integration for planning MicroG across OS, distro, image, container, VM, device, environment, userspace, pipeline, and FSA-admitted source targets. Android userspace/ROM is the first concrete adapter; non-Android targets require an explicitly qualified Android runtime or adapter and are never assumed compatible.

Primary upstream: [microG GmsCore](https://github.com/microg/GmsCore).
The microG project describes GmsCore as a FLOSS framework that provides
compatibility services for applications designed for Google Play Services.
See the [upstream project](https://github.com/microg/GmsCore) and its
[installation documentation](https://github.com/microg/GmsCore/wiki).

## Scope and ownership

- **BDFS** owns target compatibility modelling, Android userspace composition,
  image/rootfs build inputs, artifact verification, and provenance.
- **KPort** owns APK/package delivery, package metadata, and package-manager
  semantics. This integration must not create a second APK package manager.
- **FSA** owns source/forge orchestration, authorization, workflow lifecycle,
  and evidence correlation.
- microG upstream repositories remain authoritative. BDFS records pinned
  source revisions; it does not silently fork, rewrite, or vendor upstream
  source code.

## Platform-agnostic capability resolver

`scripts/bdfs-microg-capability.py` evaluates an explicit host/runtime/API declaration using `schemas/bdfs/microg-platform-target.schema.json`. It returns `supported`, `partial`, `adapter-required`, or `blocked` based on declared runtime qualification, API coverage, and source/license/provenance/security gates. Its `supported` result is only `declared-only`; independent build, signature, compatibility, and runtime evidence is still required. The resolver does not probe or modify the host and always emits `plan_only=true`, `executable=false`, and `execution_performed=false`.

Validate the example and run the focused resolver tests:

```sh
python3 scripts/bdfs-validate-manifests.py --schema-kind microg-platform-target --document integrations/microg/platform-target.example.json
python3 -m unittest discover -s tests/python -p 'test_bdfs_microg_capability.py' -v
```

## Initial Android adapter engine slice

`bdfs-microg-plan.py` validates a target manifest and emits a deterministic
component plan. It is intentionally read-only:

- no source checkout or network access;
- no APK download, build, signing, installation, or device access;
- no bootloader, root, keystore, TEE, or firmware changes;
- no attestation manipulation;
- every output sets `plan_only=true` and `executable=false`.

Example:

```sh
python3 scripts/bdfs-microg-plan.py \
  --manifest integrations/microg/target.example.json
```

The target manifest pins every selected component to a full 40-character
source revision. A repository name alone is not a reproducible source input.

## BDFS blended-namespace integration

Every MicroG target plan now carries a BDFS namespace descriptor. The default
logical namespace root is:

`var/lib/bdfs/namespaces/microg/<target_id>/`

The namespace follows the existing BDFS blend contract rather than adding a
second overlay implementation:

| Blend layer | Backend | MicroG role |
|---|---|---|
| Writable upper | Btrfs | Target-local metadata, explicit overrides, and state promoted for modification |
| Read-only lower | DwarFS | Immutable, verified MicroG artifact sets only |

The namespace exposes four stable entries:

- `manifest.json` — declared Android target and pinned component sources;
- `plan.json` — deterministic MicroG component and namespace plan;
- `artifacts/` — remains empty until APKs have been built, signature-checked,
  and qualified for the target;
- `evidence/` — build, signature, provenance, compatibility, and device-test
  evidence, when actually collected.

The contract is defined by
`schemas/bdfs/android-microg-namespace.schema.json` and illustrated in
`integrations/microg/namespace.example.json`. CI validates the example and
the planner's generated namespace descriptor.

**Important implementation boundary:** this PR defines and validates the
namespace contract and emits it in the plan. It does not mount a BDFS blend,
create a Btrfs subvolume, produce a DwarFS image, populate an APK artifact
directory, or change an Android system image. The existing BDFS blend layer
currently merges its Btrfs upper and DwarFS lower sources; wiring the new
descriptor into a privileged runtime mount/staging adapter is a later
integration milestone. Until then, artifact entries remain explicitly
unpopulated and unverified.

The Android ROM adapter must map qualified APKs into ROM-specific system or
product partitions only after the ROM owner confirms the install paths,
signing model, privileged permission allowlists, and target API compatibility.
KPort remains the APK delivery/package owner.

## Target compatibility inputs

The manifest records:

- Android API level;
- ROM lineage (AOSP, LineageOS, GrapheneOS, CalyxOS, other, or unknown);
- Android ABI;
- signing/privilege model;
- selected microG components, exact upstream repository, and source revision.

The planner deliberately does not infer compatibility from a ROM name or ABI.
A valid plan is not proof that a component builds, installs, boots, or works on
a physical device. Those states require separately collected and verified
build, package-signature, boot, and device-test evidence.

## Component selection

The first catalogue covers GmsCore, UnifiedNlp, GsfProxy, and selected
location/geocoder backends. UnifiedNlp backends are optional and independently
selected; choosing one may introduce external-service, privacy, network, and
licensing considerations. Do not assume a backend is installed or that a
proprietary location service is available.

The upstream microG organization contains repositories with different
maintenance states. Archived or deprecated repositories must not be treated
as supported simply because they remain discoverable. Re-check upstream
release and maintenance status before qualifying a target.

## SafetyNet / Play Integrity reference

[Interested-Deving-1896/safetynet-fix](https://github.com/Interested-Deving-1896/safetynet-fix)
is a fork of legacy SafetyNet workaround code, not a microG component. Its
repository metadata reports its last push in 2021; its README describes
Android 8–11-era modifications intended to defeat hardware-backed SafetyNet
attestation. It is excluded from the component catalogue and must never be
automatically built, bundled, installed, or invoked by this engine.

This integration does not implement or operationalize bypasses of SafetyNet,
Play Integrity, hardware-backed key attestation, app/device integrity checks,
or other trust controls. It may report compatibility limitations and
attestation results honestly, but must not falsify or circumvent them.
MicroG integration does not guarantee compatibility with every
Google-dependent application or any device-integrity verdict.

## Validation

Run the focused tests with:

```sh
python3 -m unittest discover -s tests/python -p 'test_bdfs_microg_plan.py' -v
```

The schema is at
`schemas/bdfs/android-microg-target.schema.json`. The planner applies
fail-closed structural and semantic checks; unsupported components,
repository mismatches, duplicate IDs, and unpinned revisions are rejected.
