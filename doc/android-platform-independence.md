# AOSP-first Android platform independence and resilience

**Status:** Architecture proposal; no runtime implementation or device validation is claimed.

## Purpose

BDFS should support Android operating-system and application products that remain useful without Google Mobile Services (GMS), Google Play, Google accounts, Firebase, proprietary Google APIs, or a single OEM's goodwill. This is a platform-independence objective, not a promise that BDFS can defeat controls embedded in certified Android devices, boot ROMs, hardware roots of trust, or OEM firmware.

This proposal adds a governance, distribution, boot-chain qualification, and privacy capability track to the existing Android pipeline. It complements:

- [#72 — AOSP/Android and Samsung build-storage pipeline](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/72)
- [#73 — BDFS live Android runtime storage architecture](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/73)
- [#39 — Android/Samsung firmware artifact intake](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/39)
- [#93 — AOSP-first platform independence implementation plan](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/93)

## 1. Threat and policy model

The November 2026 reports identify three separate risk classes:

1. **OEM and bootloader access risk.** GrapheneOS leadership has alleged that Google is pressuring OEMs and may make Pixel bootloader policies less accommodating to alternative operating systems. These are allegations and forward-looking risk scenarios, not verified universal changes. BDFS should reduce single-OEM dependence and measure each device's actual boot-chain support.
2. **Application installation and developer identity policy.** Google's published developer-verification plan says global expansion begins in January 2027 and applies to certified Android devices, with AOSP and non-certified devices exempt under the currently published policy. Scope and timing may evolve. BDFS must test certified and non-certified tracks separately; do not claim that alternative stores or direct APK downloads bypass certified-device policy.
3. **Platform privacy feature availability.** Google's current native App Lock requires core Android platform APIs and is not simply delivered to older Android releases by a Play system update. BDFS should own a framework-level privacy capability rather than rely exclusively on Google's feature rollout.

Primary references:

- [GrapheneOS allegations and bootloader/OEM risk — Android Authority, 2026-11-20](https://www.androidauthority.com/grapheneos-team-google-pressure-3737525/)
- [Developer verification global rollout — Android Authority, 2026-11-19](https://www.androidauthority.com/android-sideloading-rules-developer-verification-global-3737188/)
- [Native App Lock API limitation — Android Authority, 2026-11-20](https://www.androidauthority.com/android-native-app-lock-older-versions-3737530/)
- [Google: expanding Android developer verification in 2027](https://developer.android.com/blog/posts/android-developer-verification-2027)
- [Google: developer verification scope and FAQ](https://support.google.com/android/answer/17065026)
- [AOSP: signing builds for release](https://source.android.com/docs/core/ota/sign_builds)
- [AOSP: Verified Boot](https://source.android.com/docs/security/features/verifiedboot)
- [AOSP: bootloader locking and unlocking](https://source.android.com/docs/core/architecture/bootloader/locking_unlocking)

Keep policy facts time-stamped and scoped by region, Android release, certification status, device, distribution channel and effective date. Do not turn media reports into legal findings or engineering facts without corroboration.

## 2. Product architecture: AOSP-first, proprietary adapters optional

Define explicit product profiles:

- **AOSP-independent:** no GMS, Play Store, Play Services, Google account, Firebase, or proprietary Google API is required to build, boot, update, or use core BDFS functions.
- **Certified compatibility:** optional integration profile for products that elect to ship on certified devices or through participating stores. Record the additional registration, licensing, certification and service dependencies.
- **OEM-specific:** isolated device/product overlays and adapters; no OEM-specific assumption leaks into the portable BDFS contract.

For every optional Google service, declare:

- capability and exact dependency;
- whether it is build-time, boot-time, runtime, update-time or distribution-time;
- privacy/data flow and required permissions;
- offline/degraded behavior;
- replacement interface and migration path;
- test evidence and known limitations.

No Google endpoint should be a hard dependency for core boot, local storage, local app installation, local updates, device recovery or BDFS artifact verification in the AOSP-independent profile.

## 3. Independent application build, signing and distribution

The pipeline should produce reproducible, independently verifiable APKs and (where appropriate) app bundles. Provide an independently operated repository/catalogue with:

- signed repository metadata and key rotation/revocation;
- APK hashes, package IDs, version codes, signing-certificate fingerprints and provenance;
- SBOM, source revision, build recipe/toolchain and reproducibility evidence;
- release history, security advisories and rollback policy;
- offline verification and mirrorable metadata;
- documented direct-download and independent-store workflows.

Use project/operator-controlled release keys. Protect private keys offline or with hardware-backed custody; define backup, access control, rotation, compromise and recovery. Android requires consistent app signing identity for updates, and OTA packages must be signed by keys trusted by the target system. Public AOSP test keys are not release keys.

Distribution tracks to test independently:

1. direct APK installation where device policy permits;
2. independent app repositories/stores;
3. OEM app stores where available and accepted;
4. ADB for development and controlled test workflows;
5. Google registration as an optional compatibility path for certified-device reach, not as the project's sole identity, build or signing authority.

The currently published Google policy distinguishes certified Android devices from AOSP/non-certified builds. Do not generalize AOSP exemptions to certified OEM devices. Do not promise that direct APK distribution or an alternative store bypasses future certified-device restrictions. Keep a versioned policy matrix and retest actual installation and update behavior as rollout changes.

## 4. Boot-chain and OEM independence

A custom OS must be accepted by the device's actual boot chain. Verified Boot checks a chain from hardware root of trust through bootloader and verified partitions; locked devices boot images signed by an accepted root of trust. Unlocking is device/OEM-dependent and commonly wipes user data.

Create a device qualification record containing:

- manufacturer, model, SKU, board, SoC and hardware revision;
- bootloader lock state and user-visible unlock procedure;
- OEM unlock availability, account/region/time restrictions and policy;
- AVB version, vbmeta descriptors, rollback indices and rollback-protection behavior;
- whether a user-settable root of trust or custom signing keys are supported;
- boot, init_boot, vendor_boot, recovery and fastbootd layout;
- kernel source/config availability, GKI/vendor ABI and module signing;
- proprietary firmware/blob dependencies and redistribution rights;
- stock recovery image availability and verified recovery procedure;
- device-specific test evidence and last-known-good build.

Prefer multiple OEMs and reference devices with documented user-controlled unlock and custom signing paths. Do not depend exclusively on Pixel. A device that cannot accept an independently signed OS must be reported as unsupported for that deployment profile. BDFS cannot override fused keys, immutable boot ROM, inaccessible signing material, OEM policy or a locked bootloader.

Preserve AVB, verified boot, rollback protection and data-wipe protections. Never bypass, spoof, disable or misrepresent them. Do not spoof Play Integrity or device attestation; document when an app or service independently chooses to restrict unlocked/custom OS devices.

## 5. BDFS-native privacy and app-lock capabilities

Define a platform-level capability contract rather than copying a launcher feature and calling it equivalent to Android's system App Lock.

The contract should cover:

- credential-gated app launch and secure lock-state transitions;
- Android Keystore and StrongBox use where available;
- supported Gatekeeper/Weaver or credential-verification integration;
- notification content redaction and sensitive notification actions;
- recents/task snapshots, thumbnails and overview surfaces;
- launcher widgets, shortcuts, app suggestions and search surfaces;
- sharesheet/chooser targets, clipboard previews and accessibility exposure;
- background services, intents, deep links and cross-profile access;
- multi-user and work-profile separation;
- Direct Boot, emergency flows, biometrics, lockout and recovery;
- SELinux policy, key invalidation and data-at-rest behavior.

Implement at the Android framework/system-service level for equivalent device-wide guarantees, with version-specific integration and tests. An application-only or launcher-only lock may be a useful fallback, but must be labelled with its weaker threat model and cannot claim to protect all system surfaces. Older Android versions need their own platform/OEM integration; a Play system update cannot conjure absent framework APIs.

## 6. Updates, recovery and independent operations

- Keep OTA metadata and release signing under project/operator control.
- Preserve A/B or Virtual A/B, dynamic partitions, AVB/vbmeta, recovery, fscrypt/FBE, SELinux and vendor compatibility.
- Verify update package signatures and payload integrity before install; no unsigned fallback.
- Maintain rollback and recovery procedures for every supported device profile.
- Keep core BDFS functions operational without Google network access.
- Record Google/OEM integrations as optional dependencies with explicit failure behavior.
- Keep original firmware and signed inputs immutable; no silent repackaging or signature stripping.

## 7. Capability and evidence model

Use explicit states, not a single Android-compatible boolean:

- `supported`
- `supported_with_constraints`
- `policy_restricted`
- `unavailable_by_oem`
- `unsupported_hardware`
- `untested`
- `unknown`
- `failed`

Evidence must be scoped to device/SKU × Android release × build fingerprint × bootloader/AVB state × distribution channel × app signing identity × operation. A passing AOSP emulator test does not establish behavior on a certified Samsung or Pixel device.

## 8. Delivery phases

1. **Audit:** inventory BDFS Android pipeline, GMS/Google API references, device assumptions, signing and OTA dependencies, and existing privacy controls.
2. **Contract:** add product-profile schema, dependency declarations, device qualification schema, distribution evidence and privacy capability contract.
3. **Build independence:** compile a minimal AOSP profile without GMS/Play dependencies and without Google network access.
4. **Distribution:** create reproducible APK output, independently signed repository metadata and verification tests using synthetic/test keys only in CI.
5. **Privacy:** threat-model and prototype framework-level app lock on a virtual device; test notification/recents/sharesheet/accessibility and multi-user surfaces.
6. **Device qualification:** validate multiple OEM reference devices, first non-destructively; any physical unlock/flash requires a separate device-specific authorization and recovery plan.
7. **Release readiness:** security review, signing-key custody, OTA/recovery tests, SBOM/provenance, reproducibility and long-term maintenance.

## 9. Explicit non-goals and safety boundaries

- No bootloader unlocking, flashing, repartitioning, FRP/Knox bypass, AVB bypass, Play Integrity spoofing or destructive device operation in CI.
- No private release keys, seed phrases, Google credentials, device identifiers or proprietary firmware in source control.
- No automatic publication, production signing or deployment.
- No claim of universal device compatibility, universal sideloading availability, legal conclusions, or ability to override OEM/hardware controls.
- No mandatory Google registration, GMS, Play Store or Google account dependency in the AOSP-independent profile.

## Acceptance criteria

1. An AOSP-independent profile builds without GMS/Play dependencies and without Google network access.
2. APK and OTA outputs have verifiable signatures, provenance and independently controlled release metadata.
3. Distribution tests distinguish AOSP/non-certified from certified devices and record region, Android version, install source and effective policy.
4. Device records accurately describe bootloader, AVB, custom-root-of-trust and OEM constraints.
5. App-lock design includes a threat model and platform-level tests for notification, recents, sharesheet, accessibility, multi-user and Direct Boot surfaces.
6. OTA/recovery tests preserve AVB, encryption, SELinux, rollback and user-data protections.
7. Every compatibility claim is scoped to tested device/build/channel evidence.

**Current status:** documentation proposal only. No AOSP build, app publication, signing-key operation, device modification, bootloader action, or physical-device test has been performed.
