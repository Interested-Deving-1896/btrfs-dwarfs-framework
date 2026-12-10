# BDFS Secure OS Engine

**Status:** proposed architecture and source-audit plan  
**Contract:** provider-neutral; OP-TEE is the first TEE adapter, not the core  
**Candidate inventory:** 48 unique user-supplied repositories across OP-TEE, Samsung Knox and TPM/boot/credential integrations; no source imported by this proposal

## 1. Purpose and terminology

The BDFS Secure OS Engine provides an OS-agnostic control plane for describing, qualifying, orchestrating and collecting evidence about secure execution environments. It models secure-OS/TEE providers through explicit adapters.

“OS-agnostic” applies to the engine's schemas, policy, lifecycle, orchestration, artifact model and evidence contract. It does not mean a single secure monitor, firmware image, TEE binary or Trusted Application can run on every OS, CPU, board or boot chain.

OP-TEE is the first provider because the supplied source set is OP-TEE-heavy. It is not synonymous with the broader Secure OS Engine. Other providers may be added only when their security model and capabilities are separately represented.

## 2. Separate security models

The engine must not flatten these mechanisms into one generic “secure” checkbox:

| Mechanism | Correct classification | Important distinction |
|---|---|---|
| OP-TEE / Arm TrustZone | TEE provider | Secure-world OS and Trusted Applications depend on SoC, secure monitor, firmware and boot chain |
| KVM OP-TEE mediator | Virtualization / mediation integration | Adds a guest-to-TEE mediation path; not itself a TEE implementation |
| LiteBox | Library OS / isolation research adapter | Distinct execution/isolation model; not an OP-TEE component |
| TPM / fTPM | Measured-boot, key and platform-security service | Not a general-purpose secure OS or replacement for a TEE |
| PKCS#11 / Secure Key Services | Key-management API/service | API and TA lifecycle must be assessed independently |
| Android / Debian / Buildroot / OpenEmbedded / PetaLinux | Host OS, userspace or build-system integration | These consume or package a TEE stack; they are not secure-world providers |

Capabilities should be reported individually, with explicit unknown and unsupported states. No single boolean may imply confidentiality, integrity, isolation, attestation, secure storage, rollback protection or hardware backing.

## 3. Proposed monorepo layout

The initial layout is a logical target; final paths depend on source ancestry, license review and overlap analysis.

```text
secure-os-engine/
  secure-os-core/
    schemas/
    capabilities/
    lifecycle/
    policy/
    evidence/
  providers/
    optee/
      adapter/
      manifests/
      patches/
      tests/
  platforms/
    qemu-armv8/
    raspberry-pi/
    zynq-zcu104/
  integrations/
    android/
    debian-rootfs/
    buildroot/
    openembedded/
    petalinux/
    kvm-mediator/
  clients/
    teec/
  trusted-apps/
    secure-storage/
    ftpm/
  tools/
    trace/
    debug/
  experiments/
    litebox/
  sources/
    sources.lock.yaml
    import-policy.yaml
  licenses/
  docs/
  tests/
    fixtures/
    schema/
    metadata/
```

BDFS may host this as a first-class subsystem under an agreed integration path, while keeping BDFS core independent of OP-TEE build dependencies. A separate standalone repository is not required merely to create a monorepo: first prove the BDFS subsystem boundary and source governance. If later extraction is justified, retain the same versioned contract.

## 4. Engine responsibilities

### Provider-neutral core

- Versioned schemas for target, provider, capability, trust boundary, artifact, source pin, lifecycle operation and evidence.
- Provider discovery and capability negotiation; no implicit capability defaults.
- Declarative build/run/inspect/attest/upgrade/rollback planning.
- Policy evaluation and authorization gates.
- Immutable source and artifact references with hashes, provenance and license metadata.
- Evidence aggregation with assurance levels and explicit scope.
- Safe read-only inventory and validation as the default operation mode.
- Adapter contract and compatibility/version negotiation.

### OP-TEE adapter

- OP-TEE OS, OP-TEE Client API (TEEC), Trusted Applications, test suites and version compatibility.
- Secure monitor / TF-A / firmware dependencies and platform-specific boot integration.
- Secure storage, RPMB dependencies, crypto configuration, TA signing and lifecycle.
- Host-kernel driver and userspace client integration.
- Debug/trace controls and production-vs-development profiles.

The adapter must describe dependencies rather than pretending BDFS can supply them generically. Platform qualification remains separate for QEMU, Raspberry Pi variants and Zynq ZCU104.

## 5. Target and evidence model

Every qualification record is scoped at minimum by:

- OS and release; architecture and ABI.
- Board, SoC and SKU; CPU security extensions and hardware capabilities.
- Boot ROM, bootloader, secure monitor/TF-A and firmware versions.
- TEE provider, version, configuration and secure-world image digest.
- Host kernel, driver, userspace and client ABI.
- Toolchain, build system, source commit pins and patches.
- Trusted Application UUID, version, digest and signing identity reference (never private key material).
- Secure-storage backend, RPMB availability, rollback-counter mechanism and recovery model.
- Debug state, provisioning state and test environment.
- Operation, timestamp, evidence source and verifier identity.

Suggested assurance states:

1. `source_audited`
2. `configured`
3. `build_verified`
4. `emulated_runtime_verified`
5. `hardware_runtime_verified`
6. `production_qualified`
7. `unsupported`
8. `unknown`
9. `failed`

These are not interchangeable. QEMU success proves neither hardware isolation nor a device's secure boot chain. Build success does not prove provisioning, RPMB, rollback protection, attestation or production key custody.

## 6. Initial repository inventory

All URLs below are user-supplied repository candidates. Metadata observations are a first-pass GitHub inventory, not a source, license, security or upstream-origin audit. The default branch is not a reproducible pin; before any import, record an immutable commit SHA and verify upstream ancestry.

| Candidate | Initial classification / observation | Disposition |
|---|---|---|
| [litebox](https://github.com/Interested-Deving-1896/litebox) | Library OS supporting kernel- and user-mode execution; MIT metadata | Separate isolation research adapter; audit independently |
| [optee_qemu_armv8a_prebuilt_binaries](https://github.com/Interested-Deving-1896/optee_qemu_armv8a_prebuilt_binaries) | OP-TEE 3.15 QEMU ARMv8 prebuilt binaries | Quarantine as untrusted binary input; verify hashes, origin, licenses and provenance |
| [optee_os_raspberry_pi_4_port](https://github.com/Interested-Deving-1896/optee_os_raspberry_pi_4_port) | GitHub repository API returned 404 during initial inventory | Not available to this audit; verify spelling, visibility or access |
| [Debian-based_rootfs_with_OPTEE](https://github.com/Interested-Deving-1896/Debian-based_rootfs_with_OPTEE) | Debian-based Linaro rootfs tutorial for OP-TEE | Documentation / host rootfs integration |
| [petalinux-optee-zynq-zcu104](https://github.com/Interested-Deving-1896/petalinux-optee-zynq-zcu104) | PetaLinux integration for Zynq UltraScale+ ZCU104; MIT metadata | Board-specific build integration |
| [kvm_optee_mediator](https://github.com/Interested-Deving-1896/kvm_optee_mediator) | Linux kernel addition exposing OP-TEE to KVM guests; GPL-3.0 metadata | Separate virtualization/mediation adapter; deep kernel and security review |
| [rpi3-optee](https://github.com/Interested-Deving-1896/rpi3-optee) | Buildroot external tree for OP-TEE and verified boot on Raspberry Pi 3 | Board-specific Buildroot profile |
| [optee_android_manifest](https://github.com/Interested-Deving-1896/optee_android_manifest) | Android manifest for building OP-TEE in AOSP | Android source/build integration |
| [optee_ftrace_viewer](https://github.com/Interested-Deving-1896/optee_ftrace_viewer) | TUI viewer for OP-TEE ftrace; Apache-2.0 metadata | Optional diagnostics; trace data sensitivity review |
| [optee_os1](https://github.com/Interested-Deving-1896/optee_os1) | Qualcomm upstream staging OP-TEE OS fork; default branch qcom-next | Compare to upstream and Qualcomm delta; do not merge blindly |
| [optee-sks1](https://github.com/Interested-Deving-1896/optee-sks1) | Secure Key Services PKCS#11 TA/library | Compare ancestry and changes against optee-sks |
| [buildroot-rpi-optee](https://github.com/Interested-Deving-1896/buildroot-rpi-optee) | Buildroot Raspberry Pi OP-TEE integration | Build-system/board adapter; compare with rpi3-optee |
| [rpi-atf-optee](https://github.com/Interested-Deving-1896/rpi-atf-optee) | Raspberry Pi with Arm Trusted Firmware and OP-TEE; GPL-3.0 metadata | Boot-chain/platform integration |
| [optee_os2](https://github.com/Interested-Deving-1896/optee_os2) | OP-TEE OS fork; default branch 4.0.0/stm/maint | Compare with upstream and other OP-TEE forks |
| [optee-teec](https://github.com/Interested-Deving-1896/optee-teec) | Rust wrapper for libteec; Apache-2.0 metadata | Host client binding; audit API safety and ABI |
| [optee_os](https://github.com/Interested-Deving-1896/optee_os) | OP-TEE OS fork; default branch lf-6.6.23_2.0.0 | Identify vendor base, patch delta and supported platforms |
| [oe-optee](https://github.com/Interested-Deving-1896/oe-optee) | OpenEmbedded layer to build OP-TEE | Build-system adapter |
| [optee_ftpm](https://github.com/Interested-Deving-1896/optee_ftpm) | OP-TEE integration for Microsoft TPM 2.0 reference implementation | fTPM service/TA; separate threat and licensing review |
| [optee-sks](https://github.com/Interested-Deving-1896/optee-sks) | Secure Key Services PKCS#11 TA/library | Compare with optee-sks1; establish canonical lineage |
| [optee-apps](https://github.com/Interested-Deving-1896/optee-apps) | Trusted applications for Arm TrustZone using OP-TEE | Per-TA audit; do not treat all apps as one trust unit |
| [opteetk](https://github.com/Interested-Deving-1896/opteetk) | OP-TEE debugging tools; GPL-3.0 metadata | Optional development diagnostics; production gating |

GitHub metadata reported the repositories as non-archived where metadata was available. That does not establish active maintenance, security support, upstream status or safe reuse. License metadata marked `NOASSERTION` or absent must be treated as unresolved; inspect every repository's actual license files, notices and vendored dependencies. Repository names ending in digits are not reliable version identifiers.


## 6A. Samsung Knox, enterprise management and adjacent security candidates

The following 17 user-supplied repositories extend the source inventory. This is a metadata/description-level triage only; it is not a code audit, endorsement, compatibility statement or authorization to execute/import them. Knox is a vendor security and enterprise-management boundary, not a generic TEE provider. Model Knox SDK/enterprise APIs as a vendor integration adapter with explicit entitlement, enrollment, device-owner, licensing, network and policy prerequisites.

| Candidate | Initial classification / metadata observation | Disposition |
|---|---|---|
| [titan-tool-repair-and-unlock-source-code](https://github.com/Interested-Deving-1896/titan-tool-repair-and-unlock-source-code) | Commercial-style IMEI repair/unlock and Knox Guard server/client platform; no license metadata | High-risk repair/unlock and device-management research only; quarantine. No IMEI/FRP/Knox Guard bypass, credential handling, device modification or execution. Verify ownership, lawful authorization, source provenance and every binary/dependency. |
| [StarterApplication](https://github.com/Interested-Deving-1896/StarterApplication) | Multi-module Android starter demonstrating Knox SDK policy management; Apache-2.0; default branch `main-knox-hilt` | Candidate Android/Knox SDK sample adapter and policy test fixture; review permissions, device-owner assumptions, SDK terms and policy effects. |
| [knox-enterprise](https://github.com/Interested-Deving-1896/knox-enterprise) | Kotlin coroutine wrapper around Knox Enterprise SDK; no license metadata | Candidate vendor-SDK abstraction; resolve license and Samsung SDK redistribution/entitlement terms before reuse. |
| [knox-container](https://github.com/Interested-Deving-1896/knox-container) | Legacy example for backup, containerization and restore; last pushed 2017-01-27; no license metadata | Historical Knox container integration reference only; verify obsolete APIs and data-handling semantics; no real user-data backup/restore in CI. |
| [Samsung-S23-Ultra-MagiskDebloat](https://github.com/Interested-Deving-1896/Samsung-S23-Ultra-MagiskDebloat) | Magisk module removing system and Knox apps; GPL-3.0 | Isolated rooted-device modification research; explicitly outside the secure baseline. Do not apply to production profiles or use as a Knox integration. |
| [knox-licensing](https://github.com/Interested-Deving-1896/knox-licensing) | Reusable Samsung Knox Licensing submodule; no license metadata | Candidate licensing API adapter; secrets/entitlements stay external, least-privilege, redacted, and never stored in source or ordinary CI. |
| [knox-token](https://github.com/Interested-Deving-1896/knox-token) | Library for signing Samsung Knox API access tokens; MIT | Candidate token-signing client library; audit algorithm, canonicalization, clock/expiry, key custody, replay protection and dependency security. Private keys remain external. |
| [samsung_knox_access_token](https://github.com/Interested-Deving-1896/samsung_knox_access_token) | Generates access tokens and queries device information; no license metadata; last pushed 2022-09-26 | Historical API example; audit authentication flow, scopes, data minimization and license before any reuse. No live tenant/device calls in CI. |
| [SECKnoxTestApp](https://github.com/Interested-Deving-1896/SECKnoxTestApp) | App for testing Samsung Knox features; no license metadata | Candidate isolated test harness; inspect requested permissions and side effects; use synthetic devices/accounts and non-production policies only. |
| [KnoxTest](https://github.com/Interested-Deving-1896/KnoxTest) | Knox API integration to upload/remove device IMEIs in Knox portal; no license metadata | Sensitive enterprise inventory/portal integration; read-only fixtures by default. No IMEI upload/removal or tenant mutation without separate explicit authorization and audited sandbox. |
| [KnoxPatch](https://github.com/Interested-Deving-1896/KnoxPatch) | LSPosed module intended to restore Samsung apps/features on rooted devices; GPL-3.0 | Rooted-device compatibility research, not a secure provider. Keep isolated; do not bypass Knox attestation, device integrity or enterprise policy. |
| [SamsungPQC](https://github.com/Interested-Deving-1896/SamsungPQC) | Project description proposes a Knox-oriented PQC communications application; no license metadata | Research candidate only. Identify actual algorithms/protocols and standards, perform cryptographic review and interoperability tests; do not claim post-quantum security from project naming. |
| [samsungknox](https://github.com/Interested-Deving-1896/samsungknox) | Utilities for Samsung Knox API SDK; Apache-2.0; default branch `develop` | Candidate vendor API adapter; inspect SDK versions, auth scopes, data access and policy-changing operations. |
| [Samsung-Knox-Bypass](https://github.com/Interested-Deving-1896/Samsung-Knox-Bypass) | Explicitly described as disabling Knox security on government-issued devices; MIT metadata | **Excluded from executable integrations and secure profiles.** Retain only a risk/threat-reference record; do not import or run bypass logic, disable controls or provide operational bypass workflows. |
| [knoxpatch2](https://github.com/Interested-Deving-1896/knoxpatch2) | Claims to patch devices to use Knox after Knox Warranty Bit is blown; GPL-3.0; last pushed 2019-05-21 | Legacy device-modification research; exclude from secure execution path. Do not alter warranty fuse state, boot chain, attestation or device security state. |
| [KnoxActivator](https://github.com/Interested-Deving-1896/KnoxActivator) | Android helper library for Knox Standard activation; Apache-2.0; last pushed 2019-06-14 | Legacy activation API reference only; verify current Samsung support and authorization model. No activation or enrollment against real devices/tenants in CI. |
| [KnoxCloudService-Python](https://github.com/Interested-Deving-1896/KnoxCloudService-Python) | Unofficial Python examples for Samsung Knox Cloud Service APIs; MIT; last pushed 2023-12-25 | Candidate non-official API client reference; independently validate endpoints, authentication, terms, scopes and response handling. No production tenant mutation. |

### Knox-specific trust and integration boundaries

- Keep Knox SDK/enterprise/portal integrations separate from OP-TEE, TrustZone, TPM/fTPM and the provider-neutral secure execution core. Knox is not itself an OP-TEE implementation.
- Represent vendor capabilities as explicit, versioned adapters: policy query, policy apply, device inventory, enrollment/activation, licensing, token issuance, container management and attestation/integrity status. Mark unavailable capabilities unsupported/unknown; do not infer them from an SDK dependency.
- Default all tenant/device operations to offline fixtures or read-only inspection. Any write operation requires a separately authorized sandbox tenant, narrow scopes, human confirmation, durable audit record and rollback/compensation plan.
- Never collect, log or commit IMEIs, serials, access tokens, refresh tokens, license keys, device identifiers, tenant secrets or signing keys. Use synthetic fixtures and redaction.
- Do not bypass Knox Guard, Knox Warranty Bit, FRP, device-owner restrictions, enrollment, attestation, secure boot, AVB or enterprise policy. Do not patch a device to falsify security/attestation state.
- Root/Magisk/LSPosed experiments, device-unlock/repair tools and bypass claims are segregated from the secure baseline and cannot satisfy assurance gates.
- PQC claims require algorithm identification, standards status, cryptographic design review, implementation audit, side-channel considerations and interoperability evidence. A repository name or marketing description is not evidence of PQC security.
- Samsung SDK terms, redistribution permissions, account entitlements and API availability must be checked independently; public repository visibility does not grant rights to redistribute proprietary SDKs or credentials.

## 7. Source governance and monorepo import policy

Before import:

1. Capture canonical URL, repository ID, default branch, immutable commit SHA, tags and release refs.
2. Establish upstream origin and fork ancestry; compare branch divergence and patch series.
3. Inspect LICENSE, COPYING, NOTICE, SPDX headers, vendored dependencies and generated files.
4. Enumerate submodules, Git LFS pointers, large binaries, firmware blobs and prebuilt artifacts.
5. Generate per-source SBOM and provenance; retain original history or a verifiable import mapping.
6. Record security advisories, supported versions and maintenance state.
7. Resolve duplicate/overlapping repositories by content and ancestry, not name alone.
8. Pin toolchains, build containers and external downloads; no floating branches in reproducible builds.
9. Require an explicit review before applying local patches or changing upstream tracking.
10. Keep all source import and mirror propagation disabled until this audit is accepted.

Prefer upstream references or git submodules where they preserve clear ownership and reproducible pins. Use history-preserving subtree imports only when cross-repository integration genuinely requires a unified checkout. Do not flatten unrelated licenses or erase original authorship.

## 8. Security invariants

- Never store production TA signing keys, device secrets, HUK/REE keys, provisioning credentials or private attestation material in Git or ordinary CI artifacts.
- Keep development/test keys separate and clearly marked; no test key may be accepted as a production identity.
- No bootloader unlock, fuse change, firmware flash, secure-boot/AVB bypass, key injection, provisioning, partition writes or destructive hardware CI.
- Preserve verified boot, authentication, rollback protection, secure storage, isolation and production debug restrictions.
- Treat QEMU and emulated credentials as test-only.
- Treat traces, ftrace output, crash dumps and debug logs as potentially secret-bearing; redact and gate access.
- Do not enable a debug interface or relax a production profile to make a test pass.
- Do not publish binaries, push mirrors or deploy to devices from this design work.

## 9. Integration with existing BDFS architecture

Reuse the existing kernel-neutral target profile/capability work, artifact manifest and provenance model, source-recompilation pipeline, Android/AOSP integration and firmware-intake controls. The Secure OS Engine should be an integration domain consuming those contracts, not a competing artifact store, package manager, kernel engine or firmware distributor.

BDFS remains responsible for portable manifests, integrity, artifact lifecycle and evidence. Platform-specific build systems remain adapters. OP-TEE build logic, trusted-world components and vendor firmware remain in their respective provider/platform boundaries.

## 10. Phased implementation

1. **Inventory and governance:** pin all source candidates; audit lineage, licenses, binary assets and maintenance.
2. **Core contract:** schema, validation, capability vocabulary, assurance states and threat-boundary model.
3. **OP-TEE reference adapter:** source-pinned metadata and read-only inspection; no hardware writes.
4. **Emulation:** reproducible QEMU build/run tests using isolated test keys and fixtures; report only emulated assurance.
5. **Platform adapters:** separately qualify Raspberry Pi and Zynq paths; distinguish board revisions and boot-chain variants.
6. **Host integrations:** TEEC, Android, Debian rootfs, Buildroot and OpenEmbedded.
7. **Service adapters:** review Trusted Applications, secure storage, fTPM and PKCS#11 independently.
8. **Advanced integrations:** KVM mediation and LiteBox only after dedicated threat models and isolation semantics.
9. **Hardware qualification:** opt-in, explicitly authorized lab procedures with no unattended provisioning or destructive actions.
10. **Release governance:** signed provenance and controlled release only after independent security and license review.

## 11. Acceptance gates

- Every source candidate has an immutable pin, upstream mapping, license disposition and binary/submodule inventory.
- Schema validation rejects missing/unknown security capabilities and ambiguous assurance claims.
- Tests prove that QEMU evidence cannot be promoted to hardware-backed or production-qualified status.
- Platform profiles are independent and accurately scoped.
- No secrets or production signing material enter source, logs or artifacts.
- CI is read-only with respect to real hardware and boot state.
- Source import, mirror propagation, release and device deployment remain explicit, separately authorized actions.


## 6B. TPM 2.0, measured boot, secure boot and credential integrations

The following ten additional repositories extend the inventory. The already-listed `optee_ftpm` is intentionally not duplicated: it remains the OP-TEE-hosted fTPM candidate in section 6. These observations combine repository metadata and a limited README sample where available; they are not full source, license, cryptographic, build or hardware audits.

| Candidate | Initial classification / metadata observation | Disposition |
|---|---|---|
| [WinDiskWriter](https://github.com/Interested-Deving-1896/WinDiskWriter) | macOS application for creating Windows installer USB media; GPL-3.0. README explicitly offers Windows 11 installer patching to bypass TPM, Secure Boot and other requirements. | Optional installation-media authoring utility only, outside the trusted boot/security path. Keep requirement-bypass functionality disabled/excluded from secure profiles and never present bypassed installation as compliant or secure-boot verified. Review disk-write safeguards, image provenance, signatures and destructive-target confirmation before any execution. |
| [meta-st-x-linux-aws](https://github.com/Interested-Deving-1896/meta-st-x-linux-aws) | Yocto/OpenEmbedded layer for STM32MP13/STM32MP25 OpenSTLinux, AWS IoT Greengrass, OP-TEE and TPM-backed credential storage; branch `scarthgap`; license metadata unresolved. README documents board/distribution-specific compatibility. | Strong candidate platform integration showing OP-TEE and discrete TPM as complementary options. Keep STM32MP board/release matrices explicit; audit recipes, proprietary AWS/SW components, firmware, dependencies and license notices. No production cloud credentials in builds or logs. |
| [safeboot](https://github.com/Interested-Deving-1896/safeboot) | Linux UEFI Secure Boot and TPM-assisted boot project; GPL-2.0 metadata. README describes owner-authorized kernel/initrd, TPM-sealed disk keys and optional dm-verity read-only root. | Candidate secure-boot/measured-boot reference integration, not a generic bootloader or a guarantee of secure configuration. Audit key enrollment, PCR policy, recovery, update/rollback and distro-specific boot chain. No key enrollment, firmware changes or boot-state writes in CI. |
| [Fedora-Setup-Script](https://github.com/Interested-Deving-1896/Fedora-Setup-Script) | Fedora post-install automation; repository description mentions codecs, NVIDIA drivers and TPM decryption; GPL-3.0 metadata; branch `fedora-42`. README content is currently skeletal/template-generated. | Distro-specific provisioning recipe candidate, not a security provider. Inspect every script and package source before use; separate optional proprietary/media/driver installation from security setup. No unattended disk, boot, TPM, Secure Boot or encryption mutations. |
| [tpm-fido](https://github.com/Interested-Deving-1896/tpm-fido) | Go/Linux TPM-protected WebAuthn/U2F authenticator; MIT metadata. README fetch returned 404 during this sample, so implementation details remain unverified. | Candidate FIDO/WebAuthn authenticator adapter. Audit credential lifecycle, relying-party/origin binding, attestation semantics, TPM object authorization, PIN/biometric assumptions, recovery and phishing resistance. Do not claim TPM-backed attestation without evidence. |
| [go-tpm](https://github.com/Interested-Deving-1896/go-tpm) | Go TPM 1.2/2.0 client library; Apache-2.0 metadata. README distinguishes legacy TPM 1.2 maintenance-mode code, legacy TPM 2.0 and the newer TPMDirect API; not an official Google product. | Candidate Go TPM protocol/client library. Pin API generation and supported TPM commands; audit command authorization, session handling, error paths and transport implementations. Do not assume full TPM specification coverage. |
| [archinstall-luks2-lvm2-secureboot-tpm2](https://github.com/Interested-Deving-1896/archinstall-luks2-lvm2-secureboot-tpm2) | Arch Linux installation guide/project combining LUKS2, LVM2, Secure Boot and TPM2 key enrollment; GPL-3.0 metadata. README is currently skeletal/template-generated. | Documentation/profile candidate for an explicitly scoped Arch installation workflow. Review scripts and exact boot chain, PCR policy, key enrollment, initramfs, recovery and rollback. No real disk formatting, key enrollment or boot configuration changes in CI. |
| [tpm2-tools](https://github.com/Interested-Deving-1896/tpm2-tools) | TPM 2.0 command-line tools based on tpm2-tss; branch `master`; GitHub API did not expose license metadata in this pass. | Candidate TPM administrative/diagnostic CLI integration. Resolve license from repository files and notices. Default to simulator fixtures or read-only commands; dangerous state-changing commands require separate explicit authorization and human confirmation. |
| [tpm2-abrmd](https://github.com/Interested-Deving-1896/tpm2-abrmd) | TPM2 Access Broker and Resource Manager daemon plus TCTI client library; BSD-2-Clause metadata; branch `master`. | Candidate Linux userspace TPM broker/resource-manager adapter. Model DBus/system-service privileges, resource/session isolation, TCTI selection and kernel resource-manager coexistence; do not assume daemon availability or identical semantics across OSes. |
| [tpm2-tss](https://github.com/Interested-Deving-1896/tpm2-tss) | TCG TPM 2.0 Software Stack; BSD-2-Clause metadata; branch `master`. README describes FAPI, ESAPI, SAPI, MU and TCTI layers. | Foundational TPM userspace stack candidate. Treat each API/TCTI as a versioned integration surface; audit cryptographic dependencies, transport backends, policy handling, fuzzing and ABI compatibility. Not a TPM firmware implementation or a substitute for hardware validation. |

### TPM provider model and assurance boundaries

- Add `providers/tpm2/` as a first-class provider adapter, distinct from `providers/optee/` and the Knox enterprise adapter. The provider contract describes capabilities and evidence; it does not pretend the TPM is a general-purpose secure OS or TEE.
- Separate physical discrete TPM, firmware TPM (fTPM), virtual TPM (vTPM), software TPM simulator and remote TPM service. Record implementation, version, trust boundary, physical/virtual backing and lifecycle. Never promote simulator or vTPM evidence to physical hardware assurance.
- Represent TPM command transport and resource management independently: device/TCTI transport, tpm2-tss API layer, optional tpm2-abrmd userspace broker, in-kernel resource manager, and provider-specific clients such as go-tpm.
- Model measured boot (PCR measurements and event logs), verified boot (cryptographic authorization of boot components), Secure Boot policy, TPM sealing/unsealing, disk encryption (e.g. LUKS2), dm-verity, FIDO/WebAuthn credentials and OP-TEE secure storage as separate capabilities with explicit dependencies. One must not imply another.
- TPM sealing policy must bind to a documented PCR selection, event-log interpretation, firmware/boot component update strategy and recovery path. PCR changes can make secrets unavailable; recovery must be designed and tested without weakening policy.
- TPM-backed disk unlock is not proof that the entire boot chain is secure. Record whether keys are TPM-sealed, externally escrowed, user-authenticated or recovered; never collect secret key material in CI.
- TPM object authorization, hierarchy authorization, endorsement/storage keys, attestation keys, NV indices, PCR extension, clear, ownership changes and key provisioning are sensitive state-changing operations. CI defaults to swtpm/fixtures and read-only capability discovery. Hardware writes require a separately authorized lab procedure and explicit confirmation.
- Do not conflate measured boot with Secure Boot, TPM presence with attestation, FIDO credential storage with user verification, or fTPM with discrete TPM resistance to firmware compromise.
- Keep OS-specific consumers (Fedora, Arch, Debian-family, Windows media authoring, Yocto/OpenSTLinux) as separate adapters/profiles. Their setup scripts must not silently alter host disk layout, bootloader, Secure Boot keys, TPM ownership or encryption state.

### Revised logical subsystem domains

The growing source set supports these logical domains under the first-class BDFS Secure OS Engine; they are boundaries, not a commitment to vendor every repository into one build:

```text
secure-os-engine/
  secure-os-core/
    schemas/ capabilities/ lifecycle/ policy/ evidence/
  providers/
    optee/
    tpm2/
    knox-enterprise/
    other-tee/
  services/
    secure-storage/
    ftpm/
    measured-boot/
    attestation/
    fido-webauthn/
    cryptographic-identity/
  integrations/
    android/
    linux-secure-boot/
    linux-disk-encryption/
    debian-family/
    fedora/
    arch/
    yocto-openembedded/
    windows-install-media/
  platforms/
    qemu-armv8/ raspberry-pi/ zynq-zcu104/ stm32mp13/ stm32mp25/
  clients/
    teec/ tpm2-tss/ go-tpm/
  tools/
    tpm2-tools/ diagnostics/ trace/
  sources/
    sources.lock.yaml
    import-policy.yaml
  tests/
    fixtures/ schema/ metadata/ emulator/ hardware-lab/
```

The core remains OS-agnostic. Provider and integration support is declared per OS/release, architecture, board/SKU, TPM/TEE implementation, firmware and boot chain, transport, API/ABI and tested operation. Do not claim universal support from a repository's existence or a successful build on one target.
