# UltraSwitch Integration

BDFS-side integration for preparing explicitly selected source data and operating-system state for a future, verified migration into Incus Engine Subsystem (IES) guests.

## Project relationships

- UltraSwitch upstream: https://github.com/seanpm2001/UltraSwitch
- Working fork: https://github.com/Interested-Deving-1896/UltraSwitch
- Guest orchestration: https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem
- Guest management: https://github.com/Interested-Deving-1896/kapsule-incus-manager

The downstream UltraSwitch repository is a fork; preserve upstream provenance and licensing. The inspected prototype is not a production migration implementation: transfer is marked unavailable/not functional and inspected Python code has defects. Advertised platforms are not verified support.

## Intended architecture

BDFS owns host-side discovery, user-approved inventory, snapshots, backup staging, integrity verification and recovery. IES owns guest-backend capability discovery, guest lifecycle and destination contracts. UltraSwitch is a migration adapter only after its protocol and implementation pass security and conformance tests. KIM presents the workflow; Debian, Ubuntu, Devuan and KDE Neon entry points call the same versioned API.

```text
Existing OS / selected source
  -> BDFS inventory, snapshot and verified migration bundle
  -> UltraSwitch transport/import-export adapter
  -> IES capability and guest provisioning contract
  -> Linux / Android-Waydroid / macOS / Windows guests
  -> KIM desktop, web and CLI; Debian/Ubuntu/Devuan/KDE Neon clients
```

This is a target architecture, not a claim that these adapters or guest targets are implemented.

## Migration scope

Inventory and classify separately:
- User data and home-directory content.
- Application inventory and package/source metadata (not assume binaries are portable).
- User-selected application data and settings.
- System configuration, service definitions and hardware-specific settings.
- OS identity, release, architecture, boot mode, filesystem and dependency metadata.

Each item receives a portability classification: `restorable`, `transformable`, `export-only`, `unsupported` or `excluded`. Never silently copy host boot-critical or hardware-specific state into a guest.

A versioned migration bundle should contain source/OS/architecture metadata, file hashes, ownership/ACL/xattr metadata where supported, explicit exclusions, provenance and a signed integrity summary. Encrypt at rest and in transit; keep keys outside the bundle. Exclude secrets by default.

## Required workflow

1. Read-only source and hardware discovery.
2. Reviewable inventory and destination compatibility report.
3. User selection of data, apps, settings and destination guest.
4. Consistent snapshot/backup while preserving the source.
5. Bundle creation, integrity verification and restore test where feasible.
6. Explicit approval before guest creation or modification.
7. Provision a compatible IES guest and import only approved items.
8. Post-restore checks and a report of restored, transformed, skipped and failed items.
9. Retain source and backup until user verification and separate cleanup approval.

No automatic host replacement, source deletion, destructive repartitioning or guest overwrite. Restore should be transactional where possible, idempotent, resumable and rollback-capable.

## Cross-architecture and backend support

Portable data can be preserved across architectures, but executable applications and complete OS images may require matching architectures, emulation/translation or a compatible guest image. IES must publish a versioned capability matrix for host/guest architecture, OS family/version, container/VM mode, image format, firmware, storage and accelerators. Unsupported combinations fail closed.

Prioritize portable user data and configuration export. Restore applications through each guest OS's native package manager or approved sources. Full-system conversion is a later, separately tested capability.

## Access surfaces

- BDFS CLI/API: common planning, snapshot, bundle and verification operations.
- IES: versioned guest capability and provisioning/import contracts.
- KIM: desktop, web and CLI with common API and consent semantics.
- Debian/Ubuntu/Devuan and KDE Neon: thin clients/packages; no duplicated migration engine.

## Current implementation status

The existing `bdfs-ultraswitch` command is only a dry-run-first local-directory staging bridge into a BDFS development workspace. It does not discover devices, inventory installed apps, capture OS configuration, create migration bundles, transfer data, provision IES guests or restore data.

## Safety and acceptance requirements

Dry-run/read-only discovery by default; explicit source/destination/item consent; snapshot consistency; encryption and integrity; secret exclusion; path traversal/symlink/hard-link/metadata defenses; restore preview and capacity checks; conflict handling and rollback; no guest overwrite without separate approval; cross-architecture/backend conformance and recovery tests. Audit logs must not contain secrets or personal file contents.

## Current UltraSwitch readiness

The inspected upstream tree contains an early Ubuntu 20.04 client prototype. Its client labels transfer unavailable/not functional and inspected Python source contains syntax/logic defects. This integration does not import or execute UltraSwitch application code and makes no production transfer or restore claim.

## Dependencies and licensing

Current wrapper: BDFS `scripts/bdfs-dev.sh` and Bash 4+. UltraSwitch upstream is GPL-3.0. The BDFS wrapper is separately authored and does not incorporate UltraSwitch source; review license compatibility before combining or redistributing code.
