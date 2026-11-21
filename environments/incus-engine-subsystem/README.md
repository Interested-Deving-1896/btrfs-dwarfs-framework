# Incus Engine Subsystem userspace environment

This profile registers the cross-platform [Incus Engine Subsystem](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem) with BDFS as a **project/userspace environment**.

It is not an operating-system image and is not an additional entry in `environments/target-registry.json`. That registry remains dedicated to OS import/export targets, with KDE Neon Editions retaining the default for both directions.

## KDE Neon Editions relationship

KDE Neon Editions is the selected Linux userspace development/build-host context for the Linux component lane. It does not imply that every subsystem component can be built on KDE Neon or that all components target Linux.

The upstream subsystem currently separates these platform responsibilities:

| Platform lane | Responsibility | BDFS environment relationship |
|---|---|---|
| Linux | Linux-specific Incus tooling and guest integration | KDE Neon Editions host/build context, subject to compatibility checks |
| Android | Android and Waydroid guest integration | Separate Android build target; not treated as KDE Neon userspace |
| macOS | macOS-specific Incus tooling and integration | Separate macOS build target |
| Windows | Windows-specific Incus tooling and integration | Separate Windows build target |
| Cross-platform | Incus image publication and serving infrastructure | Separate image-server deployment context |

The profile intentionally describes platform groups rather than copying component IDs or source repositories. The authoritative component list remains [`components.yml`](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/blob/main/components.yml).

## Ownership and BDFS boundaries

- BDFS owns workspaces, filesystem snapshots, artifact manifests, integrity, provenance, and safe import/export staging.
- Incus Engine Subsystem owns its cross-platform architecture and component registry.
- Each toolkit and the image server remain independently versioned in their own repositories.
- IncusOS remains a separate specialized BDFS integration; it is not interchangeable with the broader subsystem profile.
- The BDFS adapter/ownership contract is tracked separately in [BDFS PR #20](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/pull/20).

## Implementation status

The initial profile is **registry-discovery/documentation only**. It does not yet build, package, import, export, launch, or publish Incus artifacts. The source registry is referenced but not pinned; reproducible builds require a reviewed immutable source revision and verified toolchain inputs.

Before enabling a build lane, validate the KDE Neon base image/release, architecture, package/toolchain availability, Incus API compatibility, and component-specific dependencies. Run builds in disposable least-privilege workspaces. Do not give build jobs ambient host credentials, production signing keys, Incus host sockets, or publication secrets.

No component source is vendored, no Incus instance is created, and no image is published by registering this profile.
