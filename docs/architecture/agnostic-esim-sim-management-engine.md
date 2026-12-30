# Agnostic eSIM & SIM Management Engine

**Engine ID:** `bdfs.aesme`  
**Status:** offline contract foundation; no runtime provider is enabled.

## Purpose

AESME gives BDFS a provider-neutral capability model for physical SIM/UICC cards, embedded eUICCs, removable eUICC adapters, and software SIM simulators. It separates inventory and compatibility evidence from profile lifecycle operations and from carrier subscription authority.

## Current BDFS capability finding

The reviewed BDFS baseline does not establish a first-party SIM/eSIM engine or live SIM profile management capability. Existing generic device, storage, guest and networking infrastructure may provide integration points, but must not be represented as SIM/eSIM functionality. This proposal adds the contract foundation only.

## Capability domains

- **Hardware inventory:** physical SIM/UICC, soldered eUICC, removable eUICC adapter, smart-card reader, modem and supported interfaces.
- **Software SIM:** deterministic simulator profiles and PC/SC-compatible test interfaces, strictly separated from production subscriber credentials.
- **eSIM lifecycle:** discover capability, enumerate profile metadata, download/install, enable/disable, delete and status operations through a compliant LPA/eUICC/RSP provider.
- **Profile catalog:** per-device profile inventory, labels, operator/provider metadata, lifecycle state, compatibility and provenance.
- **Profile portability:** metadata backup, catalogue synchronization, and operator-authorized transfer/re-download workflows.
- **Security and conformance:** offline schema validation, compatibility tests, and isolated authorized test harnesses.
- **Operations and observability:** usage, status, inventory and audit evidence through explicitly authorized provider APIs.

## Profile identity, mirroring and cloning

A profile record is an opaque reference plus non-secret metadata. The engine distinguishes:

1. **Individual profile:** one separately identified profile record and lifecycle.
2. **Metadata mirror:** synchronize labels, provider metadata, lifecycle state and provenance across authorized management systems. This does not copy the subscriber credential.
3. **Backup/reference:** preserve an encrypted or opaque provider-controlled recovery reference, never raw profile credentials in BDFS.
4. **Authorized transfer/re-download:** invoke the official operator/SM-DP+/eUICC workflow where supported, with user and provider authorization.
5. **Credential cloning:** explicitly unsupported. Do not duplicate IMSI/Ki, authentication keys, profile packages, activation secrets, certificates or secure-element contents to create a second working subscriber identity. Do not bypass eUICC access controls or carrier provisioning.

A “mirrored profile” therefore means metadata/management mirroring unless an operator-approved transfer mechanism is explicitly documented. A physical SIM and an eSIM profile are not interchangeable merely because both expose cellular service.

## Source repository disposition

| Source | Proposed role | Initial disposition |
|---|---|---|
| [Blockchain-Powered-eSIM](https://github.com/ArpitxGit/Blockchain-Powered-eSIM) | Wallet identity and privacy architecture research | Conceptual research; not a provisioning authority |
| [eSIM-Wallet](https://github.com/Interested-Deving-1896/eSIM-Wallet) | Android wallet/LPA integration reference | App integration candidate; inspect native permissions and profile handling |
| [optiga-connect-iot](https://github.com/Interested-Deving-1896/optiga-connect-iot) | Infineon eUICC hardware reference | Hardware/provider candidate; preserve vendor/GSMA boundary |
| [esim-guide](https://github.com/Interested-Deving-1896/esim-guide) | Consumer routing and plan transparency | Documentation and diagnostics reference |
| [esim-management-system](https://github.com/Interested-Deving-1896/esim-management-system) | Inventory and borrow/return workflow | Management UI/data model reference, not eUICC provisioning |
| [OpenRSP](https://github.com/Interested-Deving-1896/OpenRSP) | Remote SIM provisioning research | Protocol/security research; GSMA conformance and threat review required |
| [esim-on-sim](https://github.com/Interested-Deving-1896/esim-on-sim) | Removable eUICC Android management | Hardware compatibility candidate; test only with owned/test profiles |
| [ha-simbase](https://github.com/Interested-Deving-1896/ha-simbase) | SIMbase IoT account monitoring/control | Third-party API adapter candidate; activation and SMS controls gated |
| [swsim](https://github.com/Interested-Deving-1896/swsim) | Software SIM simulator / PC-SC test fixture | Isolated synthetic test provider; never a production identity source |
| [SIMTester](https://github.com/Interested-Deving-1896/SIMTester) | SIM security assessment | Quarantined lab-only security test adapter; no unattended fuzzing or third-party cards |
| [pysim](https://github.com/Interested-Deving-1896/pysim) | Programmable SIM/USIM/ISIM tooling | Lab adapter only for explicitly owned programmable cards and authorized private networks |
| [SimZonns](https://github.com/Interested-Deving-1896/SimZonns) | Historical SIM-related reference | Classification and source provenance review required |

These are source references, not approved dependencies. No source is vendored or executed by this change. Repository ownership, exact revisions, licenses, dependencies, maintenance status, and security posture must be verified before any provider is admitted. The upstream eSIM wallet README points to a related Blockchain-Powered-eSIM organization repository; this proposal retains the user-supplied repository references and does not assume they are identical.

## Provider-neutral architecture

- **BDFS core:** device capability evidence, isolation, policy validation, provenance, audit records and provider lifecycle.
- **Provider adapters:** Android EuiccManager/LPA, PC/SC readers, supported modem interfaces, eUICC vendor APIs, operator/SM-DP+ APIs and software test simulators. Each adapter declares exact supported operations and versions.
- **IES:** guest lifecycle and virtual modem/device attachment; it does not become the subscriber credential authority.
- **KIM:** authenticated guest lifecycle and migration; no raw SIM credential export.
- **KPort:** package/ABI/driver compatibility and hardware capability qualification.
- **FSA:** source pins, contracts, provenance and orchestration; no automatic carrier-side profile actions.

## Authorization and safety tiers

| Tier | Capability | Initial status |
|---|---|---|
| 0 | Offline schema checks, synthetic fixtures, static compatibility declarations | Implemented in this proposal |
| 1 | Read-only inventory and profile metadata via allowlisted adapters | Future; explicit device/user permission required |
| 2 | Staged profile operation plan, no apply | Future; requires operator/user authorization evidence |
| 3 | Download, enable, disable, delete, transfer or card programming | Not implemented; separate explicit authorization and provider-supported recovery required |
| 4 | Security testing/fuzzing | Disabled by default; isolated lab, owned test card and explicit scope required |

Never store PIN/PUK, ADM credentials, Ki/KiC/KiD, IMSI/ICCID/EID, activation codes, matching IDs, SM-DP+ confirmation codes, raw profile packages, private keys or APDU authentication material in logs, fixtures, schemas, issue comments or ordinary BDFS artifacts. Do not put secrets in environment variables or command-line arguments as a substitute for a dedicated secret broker. BDFS should store only opaque references to externally protected secret material where unavoidable.

All profile-changing operations must be explicit, user-visible, scoped to a named device/profile/provider, idempotency-aware, auditable and guarded against stale-device/profile substitution. Deletion and disablement require a recovery/availability warning. No background switching, profile deletion, activation, subscription purchase or SMS send by default.

## Validation and limitations

This PR is intended to add offline schemas, synthetic tests and architecture documentation only. Passing tests will establish contract behavior, not actual SIM/eSIM hardware support, GSMA certification, carrier interoperability, secure provisioning or network connectivity. No physical card, modem, Android device, eUICC, carrier API or production subscriber identity is accessed.
