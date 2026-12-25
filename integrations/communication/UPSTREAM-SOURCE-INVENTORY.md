# ASCE upstream source inventory

This inventory records candidate source repositories discovered for ASCE. It is not a dependency lockfile, legal review, security assessment, compatibility claim, or indication of endorsement. Before an adapter can move beyond `declared`, pin an immutable commit, confirm the canonical upstream and license at that revision, inspect maintenance/security advisories, document API compatibility and dependencies, and obtain adapter-specific acceptance evidence.

## Belledonne Communications

Candidate SIP/VoIP and real-time communication stack:

- [liblinphone](https://github.com/BelledonneCommunications/liblinphone) — Linphone user-agent library and call/session APIs.
- [linphone-sdk](https://github.com/BelledonneCommunications/linphone-sdk) — SDK packaging/build integration.
- [flexisip](https://github.com/BelledonneCommunications/flexisip) — SIP server/proxy infrastructure.
- [belle-sip](https://github.com/BelledonneCommunications/belle-sip) — SIP stack.
- [mediastreamer2](https://github.com/BelledonneCommunications/mediastreamer2) — media processing.
- [ortp](https://github.com/BelledonneCommunications/ortp) — RTP implementation.
- [bzrtp](https://github.com/BelledonneCommunications/bzrtp) — ZRTP-related library.
- [bctoolbox](https://github.com/BelledonneCommunications/bctoolbox) — shared support utilities.

Adapter boundary: SIP registration, call/session control, media negotiation/transport, presence and optional server-side services. Keep signaling, media, account provisioning and server operation distinct. Do not claim calls are end-to-end encrypted unless the negotiated media security and peer identity have been verified.

## Olvid

Candidate encrypted messaging, engine and integration sources:

- [olvid-android](https://github.com/olvid-io/olvid-android)
- [olvid-ios](https://github.com/olvid-io/olvid-ios)
- [olvid-kotlin-engine](https://github.com/olvid-io/olvid-kotlin-engine)
- [olvid-aws-server](https://github.com/olvid-io/olvid-aws-server)
- [Olvid-Bot-Protobuf](https://github.com/olvid-io/Olvid-Bot-Protobuf)
- [Olvid-Bot-Java-Client](https://github.com/olvid-io/Olvid-Bot-Java-Client)
- [Olvid-Bot-Js-Client](https://github.com/olvid-io/Olvid-Bot-Js-Client)
- [Olvid-Bot-Python-Client](https://github.com/olvid-io/Olvid-Bot-Python-Client)
- [Nextcloud-App](https://github.com/olvid-io/Nextcloud-App)
- [GrpcWebProxy-Docker](https://github.com/olvid-io/GrpcWebProxy-Docker)

Adapter boundary: official client/engine APIs and documented bot/server interfaces only. Treat client, engine, server, bot and proxy components as separate trust and deployment roles. Do not reverse engineer undocumented private APIs or expose decrypted message content to ASCE. Verify licensing and whether a given component is intended for independent redistribution before packaging.

## Karrier One and CarrierOne

Service and GitHub entities must remain separate until legal ownership and API authority are verified:

- [Karrier One website](https://www.karrier.one/)
- [Karrier One mobile page](https://www.karrier.one/mobile)
- [APItracker listing](https://apitracker.io/a/karrier-one) — third-party discovery reference only.
- [CarrierOne GitHub organization](https://github.com/carrierone)

Candidate CarrierOne GitHub projects discovered:

- [redfire-switch](https://github.com/carrierone/redfire-switch)
- [redfire-gateway](https://github.com/carrierone/redfire-gateway)
- [freeswitch](https://github.com/carrierone/freeswitch)
- [kamailio](https://github.com/carrierone/kamailio)
- [jasmin](https://github.com/carrierone/jasmin)
- [fusionpbx](https://github.com/carrierone/fusionpbx)

These are candidate telecom infrastructure codebases. Their presence under the `carrierone` GitHub organization does not prove they are official Karrier One mobile-service SDKs, nor that they share a legal owner, support policy, API or service contract. Inspect repository fork/upstream metadata and file-level licensing individually. The Karrier One service adapter remains `adapter-required` until official API specifications, authentication model, commercial terms, supported markets/devices, rate limits, data handling and service-level expectations are documented by the provider.

## Meshtastic

Candidate mesh protocol, firmware and client sources:

- [firmware](https://github.com/meshtastic/firmware)
- [protobufs](https://github.com/meshtastic/protobufs)
- [python](https://github.com/meshtastic/python)
- [rust](https://github.com/meshtastic/rust)
- [api](https://github.com/meshtastic/api)
- [mqtt](https://github.com/meshtastic/mqtt)
- [web](https://github.com/meshtastic/web)
- [network-management-client](https://github.com/meshtastic/network-management-client)
- [Meshtastic-Android](https://github.com/meshtastic/Meshtastic-Android)
- [Meshtastic-Apple](https://github.com/meshtastic/Meshtastic-Apple)
- [home-assistant](https://github.com/meshtastic/home-assistant)

Adapter boundary: documented protobuf/API/client interfaces and explicitly authorized device access. Radio region, frequency, duty-cycle, transmit-power and hardware constraints must be checked by the device/regulatory adapter. A mesh message path is not a general-purpose Internet route or a guarantee of delivery.

## ZeroTier

Candidate overlay-network sources:

- [ZeroTierOne](https://github.com/zerotier/ZeroTierOne)
- [libzt](https://github.com/zerotier/libzt)
- [zerotier-one-api-spec](https://github.com/zerotier/zerotier-one-api-spec)
- [zerotier-rust-api](https://github.com/zerotier/zerotier-rust-api)
- [go-ztcentral](https://github.com/zerotier/go-ztcentral)
- [go-ztidentity](https://github.com/zerotier/go-ztidentity)
- [zeronsd](https://github.com/zerotier/zeronsd)
- [terraform-provider-zerotier](https://github.com/zerotier/terraform-provider-zerotier)

Adapter boundary: local node/control API, authorized membership management and optional application integration. Network joining and member authorization require explicit operator approval. Overlay reachability does not replace application authentication or end-to-end encryption.

## Source admission checklist

For each exact repository and adapter release:

1. Verify canonical owner, repository lineage (upstream/fork/mirror), maintenance state and intended use.
2. Pin full commit SHA and record tag/release where applicable.
3. Inventory root and file-level licenses, notices, generated code, bundled assets and redistribution obligations.
4. Record supported language/runtime/build system, OS/architecture matrix, native dependencies and reproducibility constraints.
5. Identify documented APIs, protocol versions, compatibility policy and deprecation behavior.
6. Document credentials, permissions, network destinations, telemetry, metadata, data retention and secret storage.
7. Threat-model authentication, key custody, encryption boundaries, downgrade/fallback behavior and update channel.
8. Run adapter contract, interoperability, offline/failure, security and target acceptance tests.
9. Admit only the qualified artifact and evidence to BDFS composition; do not vendor source merely because it appears in this inventory.
