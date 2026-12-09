# BDFS Agnostic HandOff Engine

# Agnostic HandOff Engine (AHE)

## Purpose

AHE transfers artifacts and execution context between independently implemented engines and providers through a versioned, provider-neutral contract. It is a transport/orchestration boundary, not a build system, package manager, deployment engine, or authorization bypass.

## Shared contract

The canonical v1 contract is maintained by UAAPI at `schemas/agnostic-handoff/v1/handoff.schema.json`. Producers and consumers must validate the envelope before accepting a handoff. The contract carries sender/recipient identity, artifact name/media type/size/SHA-256/opaque locator, immutable provenance, authorization decision/reference, compatibility requirements, lifecycle state, and timestamps.

## Lifecycle

`pending → validated → staged → accepted`

Terminal alternatives are `rejected`, `expired`, and `failed`. Every transition is recorded with a stable handoff ID and an auditable result. Retries must be idempotent by handoff ID plus artifact digest. A consumer verifies the digest after retrieval and before use. A mismatch, missing provenance, expired request, unsupported schema, ambiguous destination, or denied authorization fails closed.

## Security invariants

- Never serialize tokens, passwords, private keys, cookies, signing material, or other secret values into an envelope, manifest, log, or artifact.
- Use opaque, access-controlled locators; resolve credentials only through the receiving provider's approved credential mechanism.
- Verify SHA-256, declared size, provenance, schema version, expiry, and destination compatibility before acceptance.
- Enforce least privilege, explicit destination allowlists, bounded size/time, replay protection, and audit records.
- No implicit install, execute, deploy, publish, merge, sign, load, boot, or destructive action. Handoff approval is not authorization to perform those downstream actions.
- Preserve original provenance and never silently rewrite source identity or qualification status.

## Direction and compatibility

The envelope supports push, pull, and bidirectional negotiation, but each adapter advertises only implemented modes. Architecture, OS family, consumer version, and capabilities are explicit requirements; unknown or conflicting requirements are rejected rather than guessed.

## Required tests

Schema positive/negative fixtures; missing and malformed digest; size mismatch; unsupported version; expired/replayed ID; denied/missing authorization; unknown destination; unavailable locator; incompatible architecture/capability; retry idempotency; secret-redaction scan; and terminal-state immutability.

## Non-goals for v1

No arbitrary remote command execution, shell interpolation, automatic installation, package-manager invocation, cross-trust-domain secret transfer, or automatic privilege escalation.


## BDFS integration

BDFS is a trusted consumer/staging and validation boundary for artifacts entering blended namespaces, RootFS/userspace environments, and BDFS-managed subsystems. It resolves opaque locators through approved adapters, stages into a quarantine area, validates digest/size/provenance/schema/compatibility, and only then exposes an accepted artifact to the intended consumer namespace.

BDFS must not duplicate source-provider build orchestration. Keep staging separate from activation: acceptance never implies installation, mount activation, package installation, service start, initramfs update, boot configuration, or filesystem mutation outside the explicitly authorized staging target. Record the source and destination namespace and retain rollback/cleanup metadata. Fail closed on path traversal, symlink escape, ambiguous namespace mapping, insufficient capacity, or unsupported architecture.
