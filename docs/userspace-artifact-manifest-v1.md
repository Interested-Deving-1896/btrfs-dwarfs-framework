# BDFS userspace artifact manifest v1

This manifest is the hand-off boundary between a qualified BDFS target profile and downstream consumers. It records artifact identity and provenance; it does not build, download, unpack, inspect, execute, publish, or sign an artifact.

## Identity and integrity

- Bind every manifest to the exact target-profile ID, schema version, and SHA-256 digest of the profile bytes.
- An available artifact requires a transport URI, media type, positive byte size, SHA-256 digest, format, and compression.
- Artifact references must use HTTPS or OCI transport. Consumers must independently verify downloaded byte count and SHA-256 before use.
- A mutable tag, branch name, filename, or package version is not an integrity identity. Prefer immutable digest-addressed object references.
- Validation never dereferences manifest URIs.

## Provenance

An available artifact requires builder name/version/image digest, CI provider/run ID/URL/commit, exact source revision, recipe digest, package-snapshot digest, and completion timestamp. Evidence URLs identify the originating run or qualification evidence. Provenance claims remain assertions until independently checked against the provider and artifact bytes.

## Lifecycle

- not-produced: no artifact exists; consumers must reject it.
- available: artifact and provenance fields are complete; consumers must still verify bytes, provenance, target compatibility and policy.
- rejected: qualification rejected the candidate; no artifact may be supplied.
- revoked: previously available evidence was withdrawn; a reason and timestamp are mandatory, and consumers must stop accepting it.

A manifest without an artifact is not usable. Metadata-only target profiles cannot be promoted to available by copying fields into a manifest.

## Consumer requirements

KPort and kde-neon-editions must fail closed for not-produced, rejected, revoked, missing or unknown states. They must compare the manifest profile digest with the exact profile bytes they validated, verify artifact size and SHA-256 independently, check target tuple and ABI compatibility, and preserve provenance through subsequent package/image assembly. They must not execute package scripts or activate repositories during manifest validation.

## Security limits

JSON Schema validates shape and formats, not cryptographic truth. This validator does not fetch artifacts, calculate digests, validate signatures, authenticate CI claims, or prove that the builder produced the bytes. No signing keys, repository trust roots, privileged operations, or package transactions are introduced.
