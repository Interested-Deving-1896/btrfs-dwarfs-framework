# Incus Engine Subsystem integration

BDFS registers [Incus Engine Subsystem (IES)](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem) as its shared Incus architecture and integration-contract provider.

This integration is deliberately **contract-first**. The current IES repository documents a component registry and cross-repository architecture, but does not yet publish a stable runtime API, service endpoint, SDK, or executable adapter contract. Consequently, this directory does not pretend that BDFS can invoke IES remotely or that IES currently owns operations performed by the local `incus` CLI.

## Ownership and responsibilities

| Concern | Owner |
|---|---|
| BTRFS/DwarFS workspaces, snapshots, exports and imports | BDFS |
| IncusOS-specific immutable-root workflow and update mechanism | `integrations/incus-os/` |
| Cross-platform Incus component registry, shared contracts and compatibility coordination | IES |
| Actual Incus daemon operations | Incus; invoked by the responsible adapter after capability and version checks |

IES remains independently versioned. Registering it does not vendor its source, make it a BDFS submodule, or make BDFS the owner of IES components.

## Consumer contract

The initial consumer relationship is:

- BDFS records IES as an optional integration provider.
- The IncusOS integration identifies IES as the shared architecture/contract source.
- BDFS-specific workspace and DwarFS operations remain available without IES.
- Existing local Incus CLI behavior remains the operational fallback.
- Consumers must not infer a runtime API from the presence of an IES checkout or from `components.yml`.
- Runtime delegation is disabled until IES publishes a versioned interface, supported transport, authentication/authorization rules, capability discovery response, compatibility policy and conformance tests.

The machine-readable registration is in [integration.yml](integration.yml).

## Capability and compatibility policy

A future runtime adapter must negotiate capabilities rather than assume that every IES component is installed. At minimum it must distinguish:

- provider absent;
- provider present but interface unsupported;
- compatible provider with a capability unavailable;
- compatible provider and capability available;
- provider response invalid or stale.

Unknown capabilities and incompatible contract versions must fail closed for delegated operations. They must not block BDFS-only operations.

## Verification status

Current status: **registered / contract-only**.

This is documentation and integration metadata, not evidence of a live IES service, remote control path, cross-repository runtime test, or production compatibility. A later implementation must add contract fixtures, negative tests, independent readback, and an exact-version end-to-end test before changing this status.
