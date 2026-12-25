# Platform Profile Userspace Capability Integration

## Purpose

BDFS integrates Linux platform-profile capabilities into OS/user-environment composition and management. It consumes LKFM's firmware-neutral provider inventory; it does not implement vendor firmware control or replace kernel provider drivers.

## Discovery and provider model

The primary kernel interface is one class device per provider:

- `/sys/class/platform-profile/platform-profile-X/name`
- `/sys/class/platform-profile/platform-profile-X/choices`
- `/sys/class/platform-profile/platform-profile-X/profile`

Providers may be backed by ACPI, an embedded controller, another platform mechanism, or software. Do not assume a provider exists just because the kernel core is enabled. Preserve provider identity and choices independently; do not flatten disjoint provider domains into one global profile list.

The ACPI aggregate paths `/sys/firmware/acpi/platform_profile` and `platform_profile_choices` are legacy compatibility interfaces when `CONFIG_PLATFORM_PROFILE_LEGACY` is enabled. They are not BDFS's primary abstraction, and aggregate writes must not be assumed atomic.

## LKFM-to-BDFS data flow

LKFM owns the canonical inventory schema, provider discovery, kernel/build provenance and qualification policy. BDFS consumes a captured LKFM inventory and renders a userspace-safe view:

```sh
python3 scripts/bdfs-platform-profile-view.py \
  --inventory /path/to/lkfm-platform-profile-inventory.json \
  --output /tmp/bdfs-platform-profile-view.json
```

The adapter validates the required provenance and provider fields, preserves each provider's choices independently, and marks a provider indeterminate if its current profile is missing or not in that provider's reported choices. It never probes or writes sysfs. The output explicitly declares `control_mode: read-only` and `profile_writes_supported: false`.

The inventory must be produced by a trusted LKFM discovery workflow with exact kernel source revision, config digest, architecture, and artifact digest. BDFS must not fabricate missing provenance or treat an unverified inventory as hardware qualification.

## BDFS responsibilities

- Render provider identity, choices, current profile, availability, and provenance from the LKFM inventory.
- Preserve separate provider domains rather than flattening all choices into one global list.
- Report unsupported, unavailable, stale, malformed, or partially observed providers explicitly.
- Integrate with KDE/desktop settings through an optional presentation adapter, without assuming every desktop or hardware platform supports the same profiles.
- Keep requested profile, observed current profile, and measured system behaviour as separate data.

## Control boundary

This integration is read-only. No profile writes, background policy changes, firmware/EC operations, sysfs mutation, host installation, module loading, boot changes, or device deployment are implemented or authorized here.

A future control adapter must be designed and authorized separately. It must require explicit user action, target exactly one provider, validate against freshly read provider choices, re-check provider identity immediately before writing, and never broadcast across providers by default. It must not automatically switch profiles based on unverified battery, thermal, workload, or performance assumptions.

The platform-profile API selects a firmware-managed operating mode. It does not report actual temperature, fan speed, power consumption, or performance. BDFS telemetry integrations must use separate qualified data sources.

## Compatibility lifecycle

Keep the legacy ACPI aggregate path as a compatibility fallback only. Do not disable `CONFIG_PLATFORM_PROFILE_LEGACY` until supported BDFS releases and other installed userspace consumers have migrated and that migration is tested. The kernel's stated removal plan is after the 2028 LTS, conditional on userspace migration.

## Validation

- Mock zero/one/multiple provider inventories, including providers with disjoint choices.
- Test malformed provenance, duplicate providers, non-canonical paths, stale profile values, and partial observations.
- Keep read-only presentation tests separate from any future opt-in write tests.
- Validate Debian, Devuan, Ubuntu, KDE Neon, and other BDFS userspaces independently; distro presence does not prove hardware support.
- Record schema/contract tests separately from live hardware qualification.

## Ownership and references

LKFM owns canonical discovery, schema, provenance, and qualification policy. Liqxanmod coordinates the shared kernel-flavour contract; Liquorix and XanMod supply their own build evidence. BDFS owns the read-only userspace view and future KDE/desktop presentation.

- https://www.kernel.org/doc/html/next/userspace-api/sysfs-platform_profile.html
- https://www.phoronix.com/news/Linux-7.5-Platform-Profile
- https://github.com/Interested-Deving-1896/Linux-Kernel-Framework-Manager
