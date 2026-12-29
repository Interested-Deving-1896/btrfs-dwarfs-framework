# Incus Engine Subsystem integration

BDFS registers [Incus Engine Subsystem (IES)](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem) as its shared Incus architecture and integration-contract provider.

IES remains independently versioned. Registering it does not vendor its source, make it a BDFS submodule, or make BDFS the owner of IES components.

## Ownership and responsibilities

| Concern | Owner |
|---|---|
| BTRFS/DwarFS workspaces, snapshots, exports and imports | BDFS |
| IncusOS-specific immutable-root workflow and update mechanism | `integrations/incus-os/` |
| Cross-platform Incus component registry, shared contracts and compatibility coordination | IES |
| Actual Incus daemon operations | Incus; invoked by the responsible adapter after capability and version checks |

## Consumer contract

- BDFS records IES as an optional integration provider.
- The IncusOS integration identifies IES as the shared architecture/contract source.
- BDFS-specific workspace and DwarFS operations remain available without IES.
- Existing local Incus CLI behavior remains the operational fallback.
- Consumers must not infer a runtime API from the presence of an IES checkout or from `components.yml`.
- Runtime delegation remains disabled in the BDFS integration manifest. The client below is an explicit, opt-in read-only conformance path, not a replacement for existing Incus operations.

The machine-readable registration is in [integration.yml](integration.yml).

## Optional local read-only client

`bdfs-ies.py` is a small BDFS consumer for the experimental IES Runtime Contract v1 local provider. It deliberately supports only discovery and `instances.inspect`.

Usage:

    python3 integrations/incus-engine-subsystem/bdfs-ies.py discover
    python3 integrations/incus-engine-subsystem/bdfs-ies.py inspect --project default --instance guest-name

The client:

- requires exact contract version `1.0.0` and a fresh descriptor/capability response;
- accepts only the configured Unix-domain socket with peer credentials required;
- requires `instances.inspect` to be explicitly `supported` with scope `ies.instances.inspect`;
- sends no mutation operations and does not invoke a shell or Incus CLI;
- performs a second, independent GET against the local Incus API socket and compares the complete metadata digest and safe result projection before returning success.

The caller therefore needs permission to access both the IES socket and the Incus API socket. The IES provider's UID-to-scope policy must separately authorize the caller. The client fails closed if either endpoint is unavailable, evidence is stale/malformed, the capability is not supported, or the provider result differs from direct Incus readback.

The client is not wired into the existing `bdfs-incusos` import/update flows and does not change their behavior. Existing BDFS/IncusOS workflows remain independent.

## Capability and compatibility policy

Unknown, malformed, stale, unsupported, unavailable or degraded capability evidence must fail closed for delegated operations. It must not block BDFS-only operations. The current local provider advertises only `instances.inspect` as supported; image operations and all instance mutations remain unsupported.

## Verification status

Current status: **registered / experimental read-only consumer**.

Unit tests cover exact-version negotiation, transport constraints, freshness, capability fail-closed behavior, metadata minimization and digest determinism. They do not replace a real Incus daemon test. Production qualification still requires a disposable Incus sandbox, exact-version provider/consumer integration, host socket permission review, service confinement, monitoring and independent end-to-end evidence. No production-ready status is claimed.
