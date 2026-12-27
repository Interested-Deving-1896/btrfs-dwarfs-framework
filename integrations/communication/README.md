# Agnostic Sovereign Communication Engine (ASCE)

BDFS integration engine for composing independently operated communication systems through explicit, capability-scoped adapters. ASCE is designed to be runtime-, OS-, distribution-, architecture-, transport- and provider-agnostic at the orchestration boundary. It does not pretend that unlike networks share a wire protocol or trust model.

## Design objective

Give BDFS environments and userspaces a consistent way to discover, qualify, configure and consume communication capabilities while retaining control over identity, credentials, routing, data placement, provider selection and lifecycle.

ASCE is a **federation/composition engine**, not a replacement for the underlying communication projects. Provider adapters remain independently versioned and optional. No provider is a mandatory dependency and no central ASCE service is required for local or peer-to-peer operation.

## Candidate upstreams and integration boundaries

These are separate candidate sources, not interchangeable implementations. The initial inventory is deliberately conservative; an adapter is not enabled merely because a repository exists.

| Candidate | Potential role | Initial integration boundary |
| --- | --- | --- |
| [Belledonne Communications](https://github.com/BelledonneCommunications) | SIP/VoIP, real-time audio/video and session infrastructure (Linphone/liblinphone, Flexisip and supporting libraries) | SIP account/session, call control, media, presence and optional conferencing adapters. Keep SIP/RTP/SRTP and server roles explicit. |
| [Olvid](https://github.com/olvid-io) | End-to-end encrypted messaging and group communication | Messaging identity, encrypted conversation, attachment and bot/API adapters. Preserve Olvid's native cryptographic and trust boundaries; do not proxy plaintext through a generic bus. |
| [Karrier One](https://www.karrier.one/) and [mobile offering](https://www.karrier.one/mobile) | Candidate carrier/mobile connectivity and service integration | Provider-specific service/API adapter only after official API, commercial terms, authentication, supported regions/devices and operational contract are verified. |
| [APItracker Karrier One listing](https://apitracker.io/a/karrier-one) | Third-party API discovery metadata | Discovery lead only; never an authoritative API specification, credential source or service guarantee. |
| [CarrierOne GitHub organization](https://github.com/carrierone) | Candidate telecom infrastructure/software projects (including repositories such as FreeSWITCH/Kamailio forks or related tooling) | Evaluate each repository independently for ownership, upstream lineage, license, maintenance, API and intended deployment. Do not assume the GitHub organization is the same legal/service entity as Karrier One. |
| [Meshtastic](https://github.com/meshtastic) | Low-power LoRa mesh messaging and device/network interfaces | Device/mesh messaging adapter using official protobuf/API contracts; respect radio-region, frequency, duty-cycle, device and encryption constraints. Mesh transport is not a substitute for Internet/SIP connectivity. |
| [ZeroTier](https://github.com/zerotier) | Encrypted virtual networking / overlay connectivity | Optional network-connectivity adapter for joining explicitly authorized virtual networks. ZeroTier connectivity is not itself an end-to-end messaging protocol or a guarantee of application-level encryption. |

The first GitHub repository inventory includes relevant upstream families such as `liblinphone`, `linphone-sdk`, `flexisip`, `olvid-android`, `olvid-ios`, `olvid-kotlin-engine`, `Olvid-Bot-Protobuf`, `firmware`, `protobufs`, `python`, `rust`, `ZeroTierOne`, `libzt`, and `zerotier-one-api-spec`. This is a discovery list, not an endorsement or a pinned dependency set. Select exact repositories, immutable revisions, licenses and supported interfaces before building adapters.

## Engine architecture

1. **Neutral capability model** — versioned contracts for identities, endpoints, message envelopes, sessions, delivery receipts, presence, attachments, device/mesh peers, network paths, policy and health. The contract describes capabilities and metadata; it does not standardize cryptographic internals or force a common wire format.
2. **Provider adapters** — isolated connectors for SIP/VoIP, Olvid messaging, carrier/mobile services, Meshtastic mesh and ZeroTier overlay networking. Each adapter declares its protocol, API version, runtime dependencies, permissions, license, provenance, data flows and supported operations.
3. **Policy and sovereignty controls** — operator-selected providers, local-first defaults, explicit consent, identity/key custody, endpoint allowlists, data residency, retention, export/deletion, auditability and fail-closed authorization.
4. **Transport selection** — select among available, authorized paths using declared policy and measured evidence. Do not silently bridge trust domains or downgrade encryption. A path being reachable does not prove a message is end-to-end encrypted.
5. **Lifecycle integration** — BDFS environment/userspace owners retain responsibility for service activation, permissions and shutdown. ASCE requests lifecycle operations through published interfaces; it does not create a second service manager.
6. **Evidence and qualification** — qualify every provider adapter × capability × target OS/architecture/runtime × API version. Distinguish declared, built, installed, reachable, interoperable and security-reviewed states.
7. **BDFS composition** — immutable verified adapter artifacts may enter the DwarFS read-only lower layer; mutable configuration, user identities and state stay in the Btrfs writable upper layer. Secrets must not be embedded in images, manifests, logs or build artifacts.

## Capability families

- Identity and endpoint discovery (provider-scoped identities; no universal identity assumption)
- One-to-one and group messaging
- Store-and-forward and delivery receipts
- Voice/video sessions and SIP registration
- Presence and availability
- Attachments and controlled file transfer
- Low-bandwidth / delay-tolerant mesh messaging
- Overlay-network connectivity
- Provider-neutral notification events
- Device enrollment, revocation and key rotation
- Health, diagnostics, export and audit evidence

Each capability is optional and provider-specific. For example, Meshtastic does not thereby gain SIP calling, Olvid does not become a generic IP router, and ZeroTier does not provide a messaging inbox. Cross-provider bridging is a separately authorized feature with explicit end-to-end encryption and metadata-loss warnings; it is disabled by default.

## Runtime and deployment independence

The engine contract is runtime-neutral. Adapters may be native libraries, local daemons, remote APIs, hardware interfaces or optional compatibility services. A target without a required adapter reports `adapter-required`; it must not be marked supported based only on the presence of an OS, runtime, package or network interface. Build systems and programming languages are adapter implementation choices, not requirements of the neutral contract.

No host probing, service startup, network joining, radio transmission, account creation, credential exchange or message sending is performed by this initial contract. The initial planner is declarative and read-only.

## Security and sovereignty requirements

- Explicit authorization for account linking, network joining, message bridging, device enrollment, remote administration and data export.
- Secrets are references to an external secret manager or OS credential store; never plaintext in JSON, YAML, source control, CI logs or generated reports.
- End-to-end encryption remains provider-native and is not terminated by the common message envelope.
- No silent plaintext fallback, protocol downgrade, cross-provider identity linking or trust-domain bridging.
- Key ownership, recovery, rotation and revocation are documented per adapter.
- Minimize metadata; make retention, telemetry, relay and service-provider dependencies visible.
- Verify signatures, source provenance, dependency licenses and adapter maintenance status.
- Respect radio spectrum rules and regional restrictions for Meshtastic hardware.
- ZeroTier network IDs and membership authorization are operator-controlled; network membership is not a substitute for application authorization.
- Report unsupported/partial states honestly; never claim sovereignty, privacy or E2EE merely because a provider is listed.

## Integration ownership

- **BDFS ASCE:** capability catalogue, target qualification, policy envelope, adapter planning, lifecycle requests through existing owners, evidence and blended-namespace composition.
- **Upstream projects/providers:** protocol implementation, native security model, API compatibility and provider service availability.
- **BDFS environment/userspace engines:** host facilities, service lifecycle, permissions and target state.
- **FSA:** source admission, immutable revisions, authorization, build/release orchestration and evidence correlation.
- **KPort:** package metadata and target-native distribution of verified adapter artifacts.
- **OS/device adapters:** activation, radio/network permissions, credential-store integration and acceptance tests.

## Initial status

This directory establishes the engine boundary and a validated, planning-only provider/capability manifest. It does **not** yet contain production adapters, credentials, a messaging daemon, SIP registrar, carrier subscription, Meshtastic radio driver, ZeroTier network joiner, cross-provider bridge, or end-to-end acceptance evidence. Those are separately qualified implementation milestones.


## ZeroTier service health and security incidents

ZeroTier remains an optional overlay-connectivity provider, not a messaging
protocol. ASCE does not implement a second ZeroTier status monitor or incident
response controller. It consumes the provider-neutral health/evidence contract
owned by [ASNE](../agnostic-sovereign-network-engine/zerotier-service-health.md)
when that capability is available. Vendor status and incident statements remain
distinct from community reports. A status or community signal may affect path
selection only through explicit policy; it never authorizes network recreation,
membership changes, credential/MFA changes, route changes or device migration.

The PEAUZTB security incident is recorded in the ASNE incident fixture. ASCE
must preserve provider-native trust boundaries and report connectivity and
security posture separately: an available overlay is not proof that its
control-plane membership configuration is trustworthy.


### Public status evidence hand-off

When ASNE's on-demand public Statuspage collector is present, ASCE may consume
its normalized, provenance-bearing snapshot as an advisory path-health input.
ASCE must retain the source URL, retrieval timestamp, raw-response digest,
parser version and evidence class; reject stale or malformed snapshots; and
never translate a vendor service indicator into a claim about a specific
customer network, peer, identity or data-plane path. ASCE does not call the
ZeroTier Central API, poll the status page independently, or persist credentials.
The current ASNE collector remains offline-fixture-tested but not live-qualified
against ZeroTier's endpoint, so ASCE must treat its output as unqualified until
that status changes through reviewed evidence.
