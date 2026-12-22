# BDFS Agnostic Device Tree Engine

The Agnostic Device Tree Engine defines a provider-agnostic contract for device-tree
metadata and build planning across boards, architectures, kernels, and bootloaders.

## Initial scope
- Describe a board target, architecture, compatible strings, kernel expectation,
  bootloader consumers, source format, overlays, bindings, and provenance.
- Normalize manifests and produce deterministic, machine-readable plans.
- Keep board-specific data explicit rather than claiming universal compatibility.
- Preserve upstream revision, license, and optional SHA-256 provenance metadata.

## Safety boundary
The initial implementation is offline and plan-only. It does not read or execute DTS
source trees, invoke dtc, resolve includes, download upstream content, probe hardware,
modify boot configuration, write boot media, or flash devices. The sample Raspberry
Pi manifest is illustrative metadata, not a tested or bootable device tree.

## Formats
- DTS: human-readable device-tree source.
- DTB: compiled device-tree blob.
- DTBO: device-tree overlay blob.

The manifest format identifies the declared input artifact. It does not assert that
the artifact compiles or is valid for a particular board. Future compiler and
binding-validation adapters must be separately versioned and tested.

## Run locally
    python3 integrations/device-tree/plan.py integrations/device-tree/examples/raspberry-pi-4.json
    python3 -m pip install jsonschema==4.23.0
    python3 -m unittest discover -s integrations/device-tree/tests -v

## Future integration gates
1. Validate manifests against the published JSON Schema in CI (implemented).
2. Add source and license inventories with immutable upstream revisions.
3. Add a versioned kernel/device-tree binding compatibility matrix.
4. Add isolated dtc compilation and overlay tests using synthetic fixtures.
5. Add artifact hashes, reproducibility checks, and signed provenance.
6. Integrate with BDFS kernel, boot, image, Incus, and architecture pipelines only
   behind explicit target compatibility checks.
7. Treat writes to firmware partitions, bootloaders, or physical devices as separate
   privileged operations requiring explicit authorization.

See [VALIDATION.md](VALIDATION.md), [source inventory](source-inventory.json), and
[compatibility matrix](compatibility-matrix.json) for the remaining gates.
