# BDFS Incus artifact intake gate

This is the first executable slice of BDFS issue #108. It qualifies an
artifact for a separate intake review using the Incus Engine Subsystem's
canonical components.yml registry. It is not an Incus importer or publisher.

## Inputs

- A BDFS artifact manifest.
- components.yml from a local checkout of an immutable upstream revision.
- A registry lock JSON with repository, full commit SHA, and SHA-256 of the
  exact components.yml bytes.
- A local payload file.

The lock is a caller-supplied provenance assertion. The tool verifies that
the registry bytes match its SHA-256 and that the registry names the canonical
subsystem repository. It does not fetch Git or resolve mutable refs.

## Admission policy

Only Linux components are eligible; Android, macOS, Windows, and
cross-platform image-server components are rejected. The artifact source
component and repository must match the registry. Source provenance requires
a full 40-character commit. Only rootfs, container-image, and vm-image kinds
and tar/incus-image payload formats are accepted.

The payload must be a regular non-symlink file with matching SHA-256 and byte
size. Secret-bearing or machine-identity-bearing artifacts are rejected.
run-hooks is forbidden; included hooks must be explicitly inert. The existing
BDFS manifest validator and read-only tar inspector are reused.

## Usage

    python3 -m pip install jsonschema PyYAML
    python3 scripts/validate-incus-artifact-intake.py artifact-manifest.json \
      --registry /path/to/Incus-Engine-Subsystem/components.yml \
      --registry-lock incus-components-lock.json --payload artifact.tar

Example registry lock shape:

    {
      "repository": "Interested-Deving-1896/Incus-Engine-Subsystem",
      "commit": "0123456789abcdef0123456789abcdef01234567",
      "sha256": "64-character SHA-256 of exact components.yml bytes"
    }

The sample SHA is illustrative, not a real revision or digest.

A successful report says eligible-for-separate-intake-review and sets
side_effects, imported, and deployed to false. It does not create an Incus
image, start a guest, publish an artifact, or enable existing incus-os
import/update commands. Those remain separately gated.

## Validation

The focused workflow uses synthetic fixtures and runs offline. It does not
download upstream source, invoke component hooks, extract archives, access
Incus endpoints, or modify host state.
