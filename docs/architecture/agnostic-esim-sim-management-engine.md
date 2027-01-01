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


## Upstream source, license and build-provenance triage (2026-12-30)

This is a bounded metadata/tree/manifest review of the 12 source references above. Revisions below identify the inspected fork snapshots. No source was built, installed, executed, connected to a SIM/eUICC/modem, or used with a carrier account. Repository license identifiers are GitHub's detected repository metadata unless a specific file is named; they are not legal conclusions.

| Repository | Inspected fork revision | License evidence | Build/dependency evidence observed | Initial disposition |
|---|---|---|---|---|
| [eSIM-Wallet](https://github.com/Interested-Deving-1896/eSIM-Wallet) | `06599b383b66b271e62e77e50a5c67740db21548` | MIT | `package.json`, `package-lock.json`, `Gemfile`, Android Gradle files/wrapper. React Native app; emulator test/build scripts exist. Manifest includes device/eUICC/identity/key-store bridge modules; implementation and permission review is required before considering any adapter. | UI/reference only; no provider execution or credential bridge. |
| [optiga-connect-iot](https://github.com/Interested-Deving-1896/optiga-connect-iot) | `586c0f8f2a617d79a5514610a32f4f0ff9afaf96` | No repository license detected; tree surfaced README only. | No conventional dependency manifest, lockfile, CI workflow or build file surfaced in the inspected tree. | Documentation/reference only; no redistribution or dependency admission without rights and provenance clarification. |
| [esim-guide](https://github.com/Interested-Deving-1896/esim-guide) | `f29c83b29bf1a854f40aaa42bbcdc4e9955909f2` | No repository license detected. | Tree surfaced README only; no conventional manifest, lockfile, CI workflow or build file surfaced. | Documentation/reference only; no redistribution assumption. |
| [esim-management-system](https://github.com/Interested-Deving-1896/esim-management-system) | `8ebb4abce9be99c98d4f73a815ed09f8fcbcd2dd` | No repository-level license detected; backend `package.json` declares MIT. | Backend and frontend package manifests; backend test script explicitly exits with “no test specified”; no lockfiles or CI workflow surfaced in the tree. Backend manifest includes authentication/database dependencies. | Data-model/UI research only; authentication, authorization, tenant isolation, secret handling and API security audit required. |
| [OpenRSP](https://github.com/Interested-Deving-1896/OpenRSP) | `d7ec21292343b87e69a44abef1621f1258d4cb63` | GPL-3.0 | Requirements/specification-heavy tree with root license; no conventional root package lock/build manifest or CI workflow surfaced in the filtered tree. | Standards/specification research only; protocol conformance and security review required. |
| [esim-on-sim](https://github.com/Interested-Deving-1896/esim-on-sim) | `9eef1821ee27b2e637c5113f2b61e10ee25479cb` | MIT | Gradle/Kotlin Android project; Gradle verification metadata, wrapper and release workflow; bundled third-party license notices are present. | Hardware compatibility research only; do not invoke privileged/device bridge paths without a separately authorized owned-device lab review. |
| [ha-simbase](https://github.com/Interested-Deving-1896/ha-simbase) | `0aae4602409ac8897b42c667172c8a5a1be8521e` | MIT | Home Assistant integration; HACS and hassfest workflows; no conventional language package lockfile surfaced in the filtered tree. | Read-only account telemetry adapter candidate only; activation, SMS and other state-changing API scopes remain disabled pending API/security review. |
| [swsim](https://github.com/Interested-Deving-1896/swsim) | `b9b86a1bb8c34eec91d2bf133f1494ea7a60ed2b` | BSD-3-Clause | Makefile, Dockerfile, Linux test workflow and three git submodules (`make-pal`, `swicc`, `tau`); submodule revisions/provenance and nested licenses need separate pinning. | Synthetic isolated simulator candidate only; no live identity or production use. |
| [SIMTester](https://github.com/Interested-Deving-1896/SIMTester) | `d197fefd0b05693147145f21b5390e8360a01b1a` | No repository-level license detected; nested GPL license files are present. | Tree contains prebuilt/binary release material; no conventional manifest or CI workflow surfaced. | Quarantined lab reference; no execution, fuzzing, card access or redistribution until binary/source/license provenance is established. |
| [pysim](https://github.com/Interested-Deving-1896/pysim) | `174fd32f17b7147724933cc3d8e33ebbb9541831` | GPL-2.0 | Python project with `pyproject.toml`, `requirements.txt`, `setup.py`, and `COPYING`; full dependency lock and hardware-facing source review not completed. | Explicitly owned test-card/private-lab research only; not an AESME runtime dependency. |
| [SimZonns](https://github.com/Interested-Deving-1896/SimZonns) | `d369b7675c3371013e6aaed7ac7b010d27487285` | GPL-3.0 metadata; multiple license files and extensive archived/template workflow content are present. | Large mixed historical tree, workflow templates and nested third-party projects; no single authoritative build/dependency graph established. | Historical/reference classification only; no import or execution. |
| Blockchain-Powered-eSIM organization source | Not resolved as a repository under the fork owner; the eSIM-Wallet fork parent is `Blockchain-Powered-eSIM/eSIM-Wallet`. | Not assessed as a separate repository. | Separate source identity and revision must be resolved before treating it as an additional dependency. | Do not infer or silently add a 13th source. |

### Cross-cutting findings

- Fork parent metadata: eSIM-Wallet → `Blockchain-Powered-eSIM/eSIM-Wallet`; optiga-connect-iot → `Infineon/optiga-connect-iot`; esim-guide → `voidmobcom/esim-guide`; esim-management-system → `Kyle-Simo/esim-management-system`; OpenRSP → `Blockchain-Powered-eSIM/OpenRSP`; esim-on-sim → `Vinciepincie/esim-on-sim`; ha-simbase → `manjotsc/ha-simbase`; swsim → `tomasz-lisowski/swsim`; SIMTester → `srlabs/SIMTester`; pysim → `simula/pysim`; SimZonns → `seanpm2001/SimZonns`.
- Five repositories have no detected repository-level license in the fork metadata (optiga-connect-iot, esim-guide, esim-management-system, SIMTester); nested/package declarations do not establish a complete repository-wide license grant.
- Dependency manifests and lockfiles are not equivalent: manifests were found for eSIM-Wallet, esim-management-system, and pysim; swsim uses submodules; esim-on-sim has Gradle verification metadata; the remaining sources have no conventional manifest/lockfile identified by this bounded tree filter.
- No license compatibility conclusion is made. No code was copied or vendored. GitHub metadata and current fork snapshots do not prove upstream synchronization, signed provenance, dependency integrity, or maintenance quality.

### Admission gates and remaining work

1. Pin each source to an upstream parent commit (not merely the fork tip), record source URL, commit, tag/signature status and content hashes.
2. Complete recursive manifests/lockfiles, transitive dependency and SBOM review, including every swsim submodule and nested SIMTester/SimZonns component.
3. Reconcile root, nested and bundled third-party licenses and notices with legal review before redistribution or linking.
4. Review security-sensitive code paths and permission models statically. Any hardware testing must be a separate, explicit, owned-device/test-profile lab authorization; it is not part of this PR.
5. Keep providers disabled by default. Only synthetic fixtures and offline contracts are in scope until independent review and provider-specific authorization.

The current AESME implementation remains a metadata/schema foundation. This audit does not authorize profile download, activation, switching, deletion, transfer, SIM programming, APDU access, modem commands, carrier API mutation, or secret handling.


## Parent-commit and nested-source verification (2026-12-31)

A second read-only pass compared four high-risk/representative fork tips against the default-branch tip of each declared upstream parent. The parent and fork refs resolved to the same commit SHA in each case; the compare result was therefore **identical / 0 ahead / 0 behind / 0 differing commits**. This establishes that these four fork snapshots were synchronized with their parent tips at the inspected moment; it does not establish source safety, signed release provenance, or license compatibility.

| Fork snapshot | Declared parent | Shared default-branch commit | Compare result |
|---|---|---|---|
| `Interested-Deving-1896/swsim` | `tomasz-lisowski/swsim` | `b9b86a1bb8c34eec91d2bf133f1494ea7a60ed2b` | Identical; 0 ahead / 0 behind |
| `Interested-Deving-1896/SIMTester` | `srlabs/SIMTester` | `d197fefd0b05693147145f21b5390e8360a01b1a` | Identical; 0 ahead / 0 behind |
| `Interested-Deving-1896/SimZonns` | `seanpm2001/SimZonns` | `d369b7675c3371013e6aaed7ac7b010d27487285` | Identical; 0 ahead / 0 behind |
| `Interested-Deving-1896/eSIM-Wallet` | `Blockchain-Powered-eSIM/eSIM-Wallet` | `06599b383b66b271e62e77e50a5c67740db21548` | Identical; 0 ahead / 0 behind |

### swsim submodule pins

The `swsim` tree has 58 entries and three gitlink submodules. The inspected `.gitmodules` URLs and pinned commits are:

| Path | Declared repository | Pinned commit | Commit signature status | Repository license metadata |
|---|---|---|---|---|
| `lib/make-pal` | `tomasz-lisowski/make-pal` | `ddfd124643d39b3399f09e9441a3028f3f3cc175` | Verified / valid | MIT |
| `lib/swicc` | `tomasz-lisowski/swicc` | `2fd3f0eb237339ff9e3056b22048d08626f0c2ca` | Verified / valid | BSD-3-Clause |
| `lib/tau` | `jasmcaus/tau` | `95448f36bbba808ce58bbed8d81f4644f0371647` | Verified / valid | MIT |

Each submodule pin resolves to a commit object and its GitHub commit-verification response reports a valid signature. This is useful provenance evidence, not a complete code or dependency audit. The submodule licenses are distinct from the parent swsim BSD-3-Clause license; preserve each submodule's license and notices if any source is ever redistributed. No submodule was cloned, built, or executed.

### SIMTester and SimZonns content evidence

- The inspected SIMTester recursive tree contains 133 entries and multiple checked-in JAR artifacts, including versioned `SIMTester.jar`, `SIMLibrary.jar`, and bundled third-party libraries. Binary hashes and names are visible in Git tree metadata, but this pass did not decompile, execute, or independently verify those artifacts against a reproducible source build. SIMTester remains quarantined pending artifact provenance, nested license reconciliation, and independent security review.
- The inspected SimZonns recursive tree contains 639 entries. License/notice paths include `LICENSE.txt`, `OldVersions/COPYING`, `OldVersions/LICENSE`, and nested GSM 03.48 clone `NOTICE.md` and `license.txt`. This confirms that a single repository-level GPL-3.0 metadata label is insufficient to characterize every historical or nested component. SimZonns remains historical/reference-only pending component-by-component origin and license mapping.
- The swsim top-level tree contains 58 entries, including `Makefile`, `dockerfile`, `.gitmodules`, and the three gitlinks. No Docker image was built and no submodule code was run.

### Revised source admission result

The four parent comparisons remove fork divergence as an immediate concern for these snapshots, but do not change their admission status. swsim remains a synthetic-only candidate; SIMTester remains quarantined; SimZonns remains historical/reference-only; eSIM-Wallet remains UI/reference-only. All live SIM/eSIM, modem, subscriber, credential, card-programming and carrier operations remain out of scope. A full SBOM, recursive third-party license review, reproducible artifact verification and independent security/legal review are still required before any source can be admitted as a runtime dependency.


## Additional upstream-parent default-branch comparisons (2027-01-01)

A further read-only provenance pass resolved the default-branch refs in both each fork and its declared upstream parent. For all seven remaining AESME source forks, the resolved fork and parent branch refs returned the same commit SHA. Each pair is therefore identical at the inspected default-branch tips (0 ahead / 0 behind / 0 differing commits). This closes the previously outstanding parent-tip comparison set for the eleven forked source repositories listed in this audit. It does not establish signed provenance, code safety, license compatibility, or completeness of the recursive dependency audit.

| Fork snapshot | Fork default branch | Declared parent default branch | Shared commit |
|---|---|---|---|
| `Interested-Deving-1896/optiga-connect-iot` | `master` | `Infineon/optiga-connect-iot:master` | `586c0f8f2a617d79a5514610a32f4f0ff9afaf96` |
| `Interested-Deving-1896/esim-guide` | `main` | `voidmobcom/esim-guide:main` | `f29c83b29bf1a854f40aaa42bbcdc4e9955909f2` |
| `Interested-Deving-1896/esim-management-system` | `main` | `Kyle-Simo/esim-management-system:main` | `8ebb4abce9be99c98d4f73a815ed09f8fcbcd2dd` |
| `Interested-Deving-1896/OpenRSP` | `main` | `Blockchain-Powered-eSIM/OpenRSP:main` | `d7ec21292343b87e69a44abef1621f1258d4cb63` |
| `Interested-Deving-1896/esim-on-sim` | `main` | `Vinciepincie/esim-on-sim:main` | `9eef1821ee27b2e637c5113f2b61e10ee25479cb` |
| `Interested-Deving-1896/ha-simbase` | `main` | `manjotsc/ha-simbase:main` | `0aae4602409ac8897b42c667172c8a5a1be8521e` |
| `Interested-Deving-1896/pysim` | `master` | `simula/pysim:master` | `174fd32f17b7147724933cc3d8e33ebbb9541831` |

The comparison used the actual default-branch names returned by repository metadata and resolved each branch ref in its own repository before comparing the resulting commit identifiers. No source content was executed or copied. Combined with the four comparisons recorded above, all eleven fork-parent pairs in the AESME source inventory have matching inspected default-branch tips. The separate Blockchain-Powered-eSIM organization source was not counted as an additional source repository; it is represented through the eSIM-Wallet and OpenRSP parent relationships already recorded.
