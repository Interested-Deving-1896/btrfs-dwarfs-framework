# Agnostic IMSI/Ki Management Engine

**Engine ID:** `bdfs.aikme`  
**Status:** offline governance and contract foundation; no credential provider or radio provider is enabled.

## Purpose

AIKME defines provider-neutral governance for subscriber identity and authentication-key lifecycle evidence across physical SIM/UICC, eUICC, software-SIM test environments and operator-controlled systems. It complements AESME (`bdfs.aesme`): AESME manages device/profile capability and lifecycle metadata; AIKME governs sensitive identity/key references, custody policy, authorization evidence and audit events.

The engine is deliberately not a subscriber-identity extraction, credential-generation, credential-recovery, SIM-cloning, radio-interception or tracking framework.

## Data classification and handling

- **IMSI:** highly sensitive subscriber identifier. Do not ingest, persist, display, export, index, log or place raw IMSI values in BDFS artifacts. Use an opaque reference issued by an authorized external system; where correlation is required, use a purpose-built privacy-preserving tokenization service outside BDFS.
- **Ki and derived authentication material (including OPc):** authentication secrets. They must remain inside the operator/vendor-controlled secure provisioning boundary or an approved dedicated secret-management/HSM boundary. BDFS must never receive the plaintext, generate it, recover it, derive it, export it, clone it or expose it to a caller.
- **eKi / wrapped key material:** still sensitive credential material. Do not store it in ordinary BDFS records, logs, fixtures, workflow inputs or artifacts. Store only an opaque external reference and non-secret custody attestations.
- **Metadata allowed:** opaque subject/key references, provider and device references, algorithm-suite identifiers, key-version labels, lifecycle state, policy identifiers, timestamps, authorization evidence references and audit correlation IDs, provided they cannot reveal subscriber identity or secret material.

## Capability domains

1. **Identity reference registry:** non-reversible opaque references and purpose-limited metadata; no raw IMSI ingestion.
2. **Key-custody governance:** external vault/HSM references, custody attestations, access-policy identifiers and separation-of-duties evidence; no key bytes.
3. **Lifecycle evidence:** provisioned/active/retired/revoked/unknown state assertions supplied by authorized providers; no direct provisioning or key operations.
4. **Rotation governance:** staged plans and attestations for operator-controlled rotation; no key generation, derivation, recovery or application.
5. **Access governance:** explicit principal, purpose, scope, expiry, approval and audit requirements; deny by default.
6. **Defensive assurance:** schema checks, synthetic fixtures, configuration review, redacted audit validation and standards mapping.
7. **AESME integration:** link a non-secret AIKME subject reference to an AESME profile reference without copying IMSI, Ki, OPc, eKi, ICCID, EID or authentication payloads.

## Explicitly unsupported

- Extracting IMSI from a phone number, modem, Android device, SIM, radio response or network traffic.
- Capturing, tracking, locating or correlating nearby subscribers or devices.
- IMSI-catcher / rogue base-station operation, SDR interception, signalling abuse or collection of cellular identifiers.
- Generating, deriving, decrypting, recovering, importing, exporting, displaying or cloning Ki, OPc, eKi or authentication vectors.
- SIM programming, authentication challenge harvesting, bypassing Android/modem/eUICC restrictions, or accessing debug/diagnostic modes to obtain subscriber secrets.
- SS7/Diameter exploitation, SIM-swap workflows, SMS interception or target-number lookup.

These exclusions apply regardless of claimed educational intent. The referenced offensive or dual-use repositories are not runtime dependencies and must not be invoked by AIKME.

## Source repository disposition

| Source | Initial finding | Disposition |
|---|---|---|
| [kiopcgenerator](https://github.com/Interested-Deving-1896/kiopcgenerator) | Generates Ki/OPc/eKi and documents Ki recovery from eKi | Quarantined; no vendoring, execution or adapter. May be cited only for high-level credential-handling risk and standards references. |
| [IRMISMI](https://github.com/Interested-Deving-1896/IRMISMI) | README describes IMSI extraction from target phone numbers and restriction bypass | Excluded from runtime and integration; defensive threat-model reference only. |
| [IMSIsting](https://github.com/Interested-Deving-1896/IMSIsting) | Broad cellular recon/security toolkit; README says there is no approval gate and retired authorization flags are ignored | Quarantined; no execution, orchestration, radio access or module integration. |
| [IMSI-catcher](https://github.com/Interested-Deving-1896/IMSI-catcher) | README describes capturing and tracking IMSIs from nearby phones | Excluded from runtime and integration; threat-model reference only. |

This is README-level reconnaissance, not a full source, dependency, license, provenance or security audit. No repository code has been cloned, vendored or executed. A future review must preserve these exclusions and must not turn the references into executable providers.

## Architecture and boundaries

- **BDFS core:** policy evaluation, opaque references, schema validation, provenance, audit evidence and provider admission.
- **AESME:** SIM/eSIM device and profile inventory/lifecycle metadata. AIKME links only opaque references.
- **Secret broker / HSM / operator systems:** sole authority for protected key material and subscriber-identity resolution. They are external; AIKME receives only scoped opaque references and signed/redacted attestations.
- **IES/KIM:** may attach supported guest devices and lifecycle contexts, but must not export credentials or subscriber identifiers.
- **KPort:** compatibility and capability evidence only.
- **FSA:** source pins, contract checks and provenance; no credential or radio actions.

## Authorization tiers

| Tier | Capability | Initial state |
|---|---|---|
| 0 | Offline schemas, synthetic fixtures, policy and audit-contract checks | Foundation only |
| 1 | Read redacted metadata and opaque references from an explicitly approved provider | Future; disabled by default |
| 2 | Prepare a non-executable custody/rotation plan | Future; requires named scope and approval evidence |
| 3 | External operator/HSM key lifecycle operation | Outside AIKME; must occur in the authorized external system |
| 4 | Radio security research | Not an AIKME capability; no capture, transmission, subscriber collection or tracking |

Every provider is disabled by default. Every request must be purpose-bound, least-privilege, time-limited, auditable and fail-closed. No raw subscriber identifiers or secret material may appear in telemetry, exceptions, traces, CI output or support bundles.

## Validation and limitations

This change adds offline governance contracts only. Synthetic tests do not establish carrier interoperability, key-management certification, HSM integration, SIM/eSIM operation or radio security capability. No live subscriber data, SIM, eUICC, modem, Android device, SDR, carrier API or secret store is accessed.
