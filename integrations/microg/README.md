# MicroG Platform Capability Integration

BDFS capability integration for planning MicroG across OS, distro, image, container, VM, device, environment, userspace, pipeline, and FSA-admitted source targets. The architectural goal is a platform-neutral MicroG capability core with explicit OS adapters. Android userspace/ROM is the first concrete adapter for Android framework/Play Services compatibility; native host capabilities must not require a complete Android runtime when a qualified native adapter exists.

Primary upstream: [microG GmsCore](https://github.com/microg/GmsCore).
The microG project describes GmsCore as a FLOSS framework that provides
compatibility services for applications designed for Google Play Services.
See the [upstream project](https://github.com/microg/GmsCore) and its
[installation documentation](https://github.com/microg/GmsCore/wiki).

The [GmsCore runtime-agnostic architecture proposal](https://github.com/Interested-Deving-1896/GmsCore/pull/1) defines the intended neutral-core/adapter split and migration stages. It is currently a documentation proposal; it does not claim the existing Android code has already been refactored.

## Scope and ownership

- **GmsCore** owns reusable MicroG service/domain logic, neutral contracts and platform adapters.
- **BDFS** owns target compatibility modelling, environment/userspace composition, image/rootfs build inputs, artifact verification and provenance.
- **KPort** owns target-native package delivery and package-manager semantics. APK is Android-specific; it is not a universal package format.
- **FSA** owns source/forge orchestration, explicit admission/authorization, workflow lifecycle and evidence correlation.
- microG upstream repositories remain authoritative. BDFS records pinned source revisions; it does not silently fork, rewrite, or vendor upstream source code.

## Platform-agnostic capability resolver

`scripts/bdfs-microg-capability.py` evaluates an explicit host/runtime/API declaration using `schemas/bdfs/microg-platform-target.schema.json`. It returns `supported`, `partial`, `adapter-required`, `unsupported`, or `blocked` based on declared capability, adapter/runtime qualification, API coverage, and source/license/provenance/security gates. A planning result is not independent acceptance evidence. The resolver does not probe or modify the host and always emits `plan_only=true`, `executable=false`, and `execution_performed=false`.

Validate the example and run the focused resolver tests:

```sh
python3 scripts/bdfs-validate-manifests.py --schema-kind microg-platform-target --document integrations/microg/platform-target.example.json
python3 -m unittest discover -s tests/python -p 'test_bdfs_microg_capability.py' -v
```

## Initial Android compatibility adapter slice

`bdfs-microg-plan.py` validates an Android target manifest and emits a deterministic component plan. It is intentionally read-only:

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

- `manifest.json` — declared target and pinned component sources;
- `plan.json` — deterministic MicroG component and namespace plan;
- `artifacts/` — remains empty until artifacts have been built, signature-checked, and qualified for the target;
- `evidence/` — build, signature, provenance, compatibility, and acceptance evidence, when actually collected.

The contract is defined by
`schemas/bdfs/android-microg-namespace.schema.json` and illustrated in
`integrations/microg/namespace.example.json`. CI validates the example and
the planner's generated namespace descriptor.

**Important implementation boundary:** this PR defines and validates the
namespace contract and emits it in the plan. It does not mount a BDFS blend,
create a Btrfs subvolume, produce a DwarFS image, populate an artifact
directory, or change an Android system image. Wiring the descriptor into a
privileged runtime mount/staging adapter is a later integration milestone.
Until then, artifact entries remain explicitly unpopulated and unverified.

KPort remains the package delivery owner. An Android ROM adapter may map
qualified APKs into ROM-specific partitions only after the ROM owner confirms
install paths, signing model, privileged permission allowlists, and API compatibility.

## Target compatibility inputs

The manifest records the host OS/distribution/release/architecture and target form, as well as any requested Android API/runtime compatibility surface. The planner does not infer compatibility from a ROM name, OS name or ABI. A valid plan is not proof that a component builds, installs, boots, or works on a physical device. Those states require separately collected and verified build, package-signature, host/runtime and acceptance-test evidence.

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
