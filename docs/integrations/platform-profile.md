# Platform Profile Userspace Capability Integration

## Purpose

BDFS integrates Linux platform-profile capabilities into OS/user-environment composition and management. It consumes the kernel's firmware-neutral provider interface; it does not implement vendor firmware control or replace kernel provider drivers.

## Discovery

Discover each provider independently under:

- `/sys/class/platform-profile/platform-profile-X/name`
- `/sys/class/platform-profile/platform-profile-X/choices`
- `/sys/class/platform-profile/platform-profile-X/profile`

The provider class device is the primary interface on both ACPI and non-ACPI systems. A provider may be backed by ACPI, an embedded controller, another platform mechanism, or software. Do not assume a provider exists just because the kernel core is enabled.

The ACPI aggregate paths `/sys/firmware/acpi/platform_profile` and `platform_profile_choices` are legacy compatibility interfaces when `CONFIG_PLATFORM_PROFILE_LEGACY` is enabled. BDFS should not make them its primary abstraction, and must not assume aggregate writes are atomic.

## BDFS responsibilities

- Discover and expose a read-only inventory of provider identity, choices, current profile, availability, and provenance.
- Preserve separate provider domains rather than flattening all choices into one global list.
- Present a user-facing selection only when the provider and choice are currently available.
- Integrate with KDE/desktop settings through an optional adapter, without assuming every desktop or hardware platform supports the same profiles.
- Keep requested profile, observed current profile, and measured system behaviour as separate data.
- Report unsupported, unavailable, permission-denied, stale, or partially observed providers explicitly.

## Control boundary

This initial integration is read-only. No profile writes, background policy changes, firmware/EC operations, sysfs mutation, host installation, module loading, boot changes, or device deployment are implemented or authorized here.

A future control adapter must:
1. require explicit user action;
2. target one provider instance;
3. validate the requested value against that provider's freshly read `choices`;
4. re-check provider identity and presence immediately before writing;
5. report the exact provider result and never broadcast across providers by default;
6. avoid automatic switching based on unverified battery, thermal, workload, or performance assumptions.

The platform-profile API selects a firmware-managed operating mode. It does not report actual temperature, fan speed, power consumption, or performance. BDFS telemetry integrations must use separate qualified data sources.

## Compatibility lifecycle

Keep the legacy ACPI aggregate path as a compatibility fallback only. Do not disable `CONFIG_PLATFORM_PROFILE_LEGACY` until supported BDFS releases and other installed userspace consumers have migrated and that migration is tested. The kernel's stated removal plan is after the 2028 LTS, conditional on userspace migration.

## Validation

- Mock zero/one/multiple provider inventories, including providers with disjoint choices.
- Test provider disappearance, stale reads, permissions, malformed values, and non-ACPI systems.
- Keep read-only discovery tests separate from future opt-in write tests.
- Validate on Debian, Devuan, Ubuntu, KDE Neon, and other BDFS userspaces independently; distro presence does not prove hardware support.
- Record compile/API tests separately from live hardware qualification.

## Ownership and references

LKFM owns the canonical schema, provenance, and qualification policy. Liqxanmod coordinates the shared kernel-flavour contract; Liquorix and XanMod supply their own build evidence. BDFS owns userspace discovery/presentation and environment integration.

- https://www.kernel.org/doc/html/next/userspace-api/sysfs-platform_profile.html
- https://www.phoronix.com/news/Linux-7.5-Platform-Profile
- https://github.com/Interested-Deving-1896/Linux-Kernel-Framework-Manager
