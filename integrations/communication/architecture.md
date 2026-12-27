# ASCE architecture and lifecycle

## Data and control planes

The control plane carries adapter declarations, policy decisions, target capabilities and evidence references. The data plane remains owned by each native protocol/provider. ASCE must not funnel all message contents through a central broker by default.

```text
BDFS target / userspace
        |
        +-- ASCE capability resolver + policy gate
                |
                +-- SIP / real-time adapter -------- Belledonne stack
                +-- E2EE messaging adapter -------- Olvid
                +-- carrier/mobile adapter -------- Karrier One (subject to API validation)
                +-- telecom software adapter ------ individually qualified CarrierOne repos
                +-- LoRa mesh adapter ------------- Meshtastic
                +-- overlay connectivity adapter - ZeroTier
                |
                +-- normalized events + evidence (metadata only by default)

FSA: source admission / authorization / release orchestration
BDFS: target qualification / composition / provenance / verification
KPort: package metadata / target-native delivery
OS owners: activation / permissions / lifecycle
```

## Neutral contract principles

- Use stable, versioned identifiers and explicit capability names.
- Keep provider-native identifiers namespaced; do not collapse unrelated identities into a single global user ID.
- Keep payloads opaque unless a provider adapter has a documented, authorized conversion.
- Carry timestamps, expiry, delivery semantics and provenance explicitly.
- Represent offline, delayed, best-effort, at-least-once and confirmed delivery distinctly.
- Declare whether content is end-to-end encrypted, hop-encrypted, plaintext or unknown; unknown is never upgraded to encrypted by inference.
- Separate connectivity from application communication.
- Require explicit opt-in for bridging and disclose metadata exposure and cryptographic boundary changes.
- Treat API trackers and third-party listings as discovery metadata only.

## Capability qualification states

`declared` → `source-pinned` → `built` → `installed` → `reachable` → `interoperability-tested` → `security-reviewed` → `qualified`.

A state may not be skipped. Evidence is scoped to exact adapter version, provider/API version, target OS/release, architecture and runtime. Requalification is required when any of those inputs change.

## Planned implementation phases

1. **Contract foundation (this change):** schema, read-only resolver, provider inventory, security boundary and tests.
2. **Source qualification:** choose authoritative upstream repositories and exact revisions; record SPDX/license, maintenance, build and API evidence.
3. **Adapter contracts:** define narrow per-provider interfaces and conformance fixtures; no common wire protocol is imposed.
4. **First adapters:** start with low-risk, locally testable adapters (e.g. a Meshtastic client interface and a ZeroTier local control-plane adapter) after their APIs and authorization requirements are audited. SIP and Olvid adapters require their own protocol/security integration plans. Carrier One integration waits for official API documentation and service terms.
5. **Lifecycle wiring:** integrate through existing BDFS environment/userspace/service owners; no duplicate service manager.
6. **Qualification and release:** cross-target CI, interoperability tests, threat model, reproducible build, package signing, provenance and explicit deployment approval.
7. **Optional federation/bridging:** only after per-provider E2EE boundaries and user consent can be preserved or clearly downgraded; disabled by default.

## Out of scope for the contract foundation

- Central message relay or broker that sees plaintext.
- Automatic account registration, credential provisioning or network joining.
- Automatic radio transmission or configuration of frequency/power.
- Silent bridge between Olvid, SIP, Meshtastic, carrier SMS or other networks.
- Claiming a single identity across providers.
- Treating ZeroTier as a messaging protocol or Meshtastic as general Internet access.
- Treating APItracker as the provider's official API documentation.
