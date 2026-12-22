# Pi agent runtime integration (optional)

This directory defines a **proposed, disabled-by-default integration profile** for qualifying the Interested-Deving-1896 Pi fork as a disposable BDFS workspace workload. It does not vendor Pi, install Node.js, invoke the Pi CLI, or grant execution permission.

## Ownership

- **Framework** owns agent-runtime lifecycle, capability negotiation, and evidence contracts.
- **UAAPI** owns provider-neutral model/agent request and response schemas.
- **BDFS** owns reproducible workspace construction, disposable environment lifecycle, filesystem snapshots, and artifact import/export.
- **FSA** owns governed automation, repository mutations, workflow dispatch, and authorization.
- **Pi** is an optional upstream-derived implementation, not a policy authority or source of canonical contracts.

## Intended lifecycle

1. Resolve a reviewed Pi source pin and package lock/SBOM from a qualified artifact source.
2. Create an ephemeral Incus container or VM from a reviewed BDFS environment profile.
3. Use a non-root identity, read-only source mount, isolated scratch/output mount, no host socket/device mounts, and no repository/provider credentials.
4. Keep network disabled unless a separately reviewed allowlist is required for a specific qualification test.
5. Apply CPU, memory, disk, wall-clock, process, and output limits outside Pi.
6. Collect output hashes, logs with secret redaction, runtime/package provenance, and test evidence.
7. Snapshot/export only the output workspace; destroy the disposable environment and verify host/workspace isolation.

BDFS snapshot and export operations do not make generated output trusted. Promotion into source trees, package repositories, OS images, or release artifacts remains a separate reviewed action.

## Current qualification status

- Profile: proposed / disabled.
- Pi execution: not enabled.
- Runtime/package pin: not qualified.
- Network/provider access: disabled.
- Host integration: prohibited by default.
- Production credentials: prohibited.
- Tests: documentation/profile review only; no Pi code is run.

See `profile.yml` for the machine-readable initial policy. This is not yet a BDFS engine registration or executable integration.
