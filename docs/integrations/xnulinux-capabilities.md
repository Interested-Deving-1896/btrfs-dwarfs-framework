# xnulinux platform capability contract

BDFS owns the shared versioned platform-capability schema at [`schemas/xnulinux-platform-capability.schema.json`](../../schemas/xnulinux-platform-capability.schema.json). xnulinux is the runtime consumer and evidence producer; FSA coordinates repository and CI lifecycle; KPort consumes qualified build and package metadata.

## Contract rules

- A detected CPU/device is not automatically usable or supported.
- Every profile is tied to an exact xnulinux source revision, Linux kernel release, headers identity, host architecture, and test evidence.
- Qualification is monotonic only when new evidence is recorded; stale evidence must not silently qualify a changed kernel, source revision, or device.
- Host CPU architecture and guest-visible macOS device capabilities are separate dimensions.
- GPU, storage, network, input and display support are qualified independently.
- The current ARM64/PAC/4 KiB-page baseline remains the reference profile. Other architectures remain candidates until their architecture adapter passes build and runtime gates.
- Profile state values are defined by the schema: candidate, buildable, boot-tested, runtime-qualified, unsupported, blocked.

## Consumers

| Consumer | Contract use |
|---|---|
| xnulinux | Validate prerequisites, select Linux architecture/device adapters, publish test evidence |
| FSA | Validate schema and evidence freshness; coordinate dependency, workflow and consumer reconciliation; enforce protected execution gates |
| KPort | Select compatible build recipes and publish artifacts only for explicitly qualified target profiles |
| BDFS | Maintain schema, hardware inventory adapters, profile validation and evidence records |

## Safety boundaries

The profile is descriptive and advisory until a separate authorization decision permits privileged execution. It must never trigger module insertion, service installation, disk mutation, or a macOS boot by itself. Do not store secrets, Apple binaries, trust caches, or macOS disk images in a profile.

## Initial reference profile

The initial profile should describe the existing ARM64 host requirements from xnulinux documentation, including PAC/FEAT_PAuth, 4 KiB pages, Linux kernel/header identity and the documented RAM reservation. The Apple Silicon Linux VM/Venus and DGX Spark/CPU-rendering setups must be represented as distinct device profiles. Do not mark a generic GPU capability as qualified based on either profile.

## BDFS read-only host inventory adapter

BDFS now provides `scripts/bdfs-xnulinux-inventory.py`, the authoritative read-only Linux host inventory adapter for this contract:

```sh
python3 scripts/bdfs-xnulinux-inventory.py \
  --source-revision "$XNULINUX_SOURCE_REVISION" \
  --output /tmp/xnulinux-platform-profile.json
```

The adapter records host OS/kernel/page size, CPU architecture/features, memory counters, matching kernel-header presence, and device identities visible under sysfs (block, network, input and DRM/display classes). Device status is always `detected`; the profile qualification state is always `candidate`. It does not load modules, reserve memory, change kernel settings, or infer GPU usability from device presence.

Validate the output with:

```sh
python3 scripts/bdfs-validate-manifests.py \
  --schema-kind xnulinux \
  --document /tmp/xnulinux-platform-profile.json
```

The adapter has regression tests that validate its output against this schema and assert that discovered devices are never marked tested. Hardware qualification remains a separate test/evidence process.
