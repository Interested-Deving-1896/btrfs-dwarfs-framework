# ASE upstream and evidence inventory

This is a candidate inventory, not a source-admission decision. Before importing or executing any source, FSA must verify canonical repository identity, immutable commit, upstream/fork lineage, license and notices, maintenance, API/specification compatibility, security posture, redistribution rights and target support.

| Candidate | Observed role | ASE treatment / outstanding checks |
|---|---|---|
| [Karrier One](https://www.karrier.one/) | Carrier/connectivity service entity | Candidate provider adapter only. Obtain authoritative API docs, supported countries/networks, plan/activation lifecycle, auth model, terms, data handling and support commitments directly from the provider. |
| [Karrier One mobile](https://www.karrier.one/mobile) | Mobile service/product information | Product discovery only; does not establish a public provisioning API or Android/iOS SDK contract. |
| [APItracker Karrier One](https://apitracker.io/a/karrier-one) | Third-party API discovery listing | Non-authoritative metadata. Never use as the API contract, source of credentials, or evidence of provider support. |
| [CarrierOne GitHub organization](https://github.com/carrierone) | GitHub organization named CarrierOne | Evaluate repositories individually. Do not conflate this organization with Karrier One or infer common ownership/endorsement. |
| [Interested-Deving-1896/esim-on-sim](https://github.com/Interested-Deving-1896/esim-on-sim) | Fork of Vinciepincie/esim-on-sim; Android application for removable eUICC cards | Potential Android/removable-eUICC adapter reference. Upstream describes SGP.22-oriented management and root/Shizuku/Wireless-debugging access. Not the built-in Android eUICC API and not a general cross-platform LPA. Confirm fork delta, license, card compatibility and supported operations before integration. |
| [Interested-Deving-1896/optiga-connect-iot](https://github.com/Interested-Deving-1896/optiga-connect-iot) | Fork of Infineon/optiga-connect-iot; OPTIGA Connect IoT eUICC hardware/product material | Hardware/module integration candidate, not a generic eSIM provisioning service. Verify module SKU, datasheet, SDK, host interface, certification, lifecycle and commercial availability with Infineon. |
| [Interested-Deving-1896/sigmo](https://github.com/Interested-Deving-1896/sigmo) | Fork of damonto/sigmo; self-hosted cellular-modem management UI/API | Candidate modem-control adapter. Modem inventory/configuration and radio operations must be separate from eUICC profile provisioning and require device-specific authorization. |
| [Interested-Deving-1896/OpenRSP](https://github.com/Interested-Deving-1896/OpenRSP) | Fork of [Blockchain-Powered-eSIM/OpenRSP](https://github.com/Blockchain-Powered-eSIM/OpenRSP), GPL-3.0 | Research/implementation candidate for remote SIM provisioning. Do not assume GSMA certification, production security, decentralization claims, or compatibility with commercial SM-DP+/eUICC deployments. Preserve GPL-3.0 obligations and verify fork lineage. |
| [Blockchain-Powered-eSIM](https://github.com/Blockchain-Powered-eSIM) | Upstream GitHub organization for OpenRSP | Research ecosystem; assess each repository separately. A blockchain design does not replace GSMA trust anchors or operator authorization. |
| [Telnyx manual eSIM activation guide](https://github.com/team-telnyx/knowledge-base/blob/main/wiki%2Fsupport-docs%2Farticles%2F10067533-manual-esim-activation-guide.md) | Provider-specific manual activation guidance | Describes retrieving a Telnyx activation code and entering SM-DP+ address/matching ID; modem setup depends on modem manufacturer. Treat activation codes as secrets and do not generalize Telnyx API semantics to other providers. |
| [TelcoSec SIM/eSIM research](https://github.com/TelcoSec/.github/blob/main/profile%2Fdocs%2Fsim-esim-research.md) | Security research index | Threat-model and test-case discovery only. Validate references and findings independently; research tools are not production dependencies. |
| [Android eSIM overview](https://source.android.com/docs/core/connect/esim-overview) | Android platform eSIM architecture/documentation | Platform-specific adapter reference. Android's LPA/euicc APIs and permissions do not establish equivalent APIs on other OSes. Pin the Android API level and OEM/device support matrix. |

## Standards and protocol distinctions

- Consumer RSP (commonly GSMA SGP.22), IoT RSP (SGP.32), and M2M RSP (SGP.02) are distinct architecture/specification families. The adapter contract must identify the exact family and version; do not silently translate one into another.
- SM-DP+, SM-DS, LPA, eUICC, EID and activation-code roles must remain explicit. An activation code is sensitive input, not ordinary configuration.
- Android's platform eSIM stack is one OS adapter, not the ASE core.
- A removable eUICC card managed by an Android application is distinct from a device's soldered/built-in eUICC.
- Hardware module integration (OPTIGA Connect IoT) is distinct from carrier subscription management.
- Modem management (Sigmo) is distinct from profile provisioning and operator authorization.

## Admission checklist

- [ ] Canonical upstream and fork/source lineage recorded.
- [ ] Full immutable commit SHA and signed/tag provenance recorded.
- [ ] License, notices, patents and redistribution compatibility reviewed.
- [ ] Official API/SDK/specification version and deprecation policy recorded.
- [ ] Authentication scopes, secret handling and data residency documented.
- [ ] Device, eUICC, modem, OS, architecture and radio capability matrix established.
- [ ] Applicable GSMA/3GPP/ETSI and regulatory requirements identified.
- [ ] Threat model covers profile theft, replay, downgrade, wrong-device install, unauthorized deletion/switching, SIM swap and supply-chain compromise.
- [ ] Interoperability and negative tests pass against authorized test equipment/provider sandbox.
- [ ] Operator/provider authorization and production support confirmed.
