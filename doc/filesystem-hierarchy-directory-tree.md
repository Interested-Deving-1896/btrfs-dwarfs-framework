# BDFS Filesystem Hierarchy and Directory Tree Architecture

**Status:** proposed architecture and audit baseline. **Tracking:** https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/160

## Purpose

BDFS should provide two cooperating but independently testable capabilities:

- **Filesystem Hierarchy Engine (FHE):** models, selects and validates the layout of an installed target filesystem (RootFS).
- **Directory Tree Engine (DTE):** inventories, compares, generates, validates and safely migrates concrete directory trees, including this source repository and staged target RootFS trees.

FHE answers where installed-system objects belong and under which policy. DTE answers what exists, what should exist, and how to reconcile the difference. They must not collapse into one engine.

## Three distinct hierarchies

1. **Repository/source hierarchy:** source code, tests, workflows, docs, vendored code and build metadata in this Git repository.
2. **Installed RootFS hierarchy:** paths inside a target operating-system root, following the target distribution's conventions and FHS compatibility requirements.
3. **BTRFS storage hierarchy:** subvolumes, snapshots, DwarFS images, mountpoints, promotion/demotion and recovery relationships.

A Git path is not automatically an installed path. A BTRFS subvolume name is not an FHS directory. Each hierarchy has its own schema and lifecycle.

## Engine responsibilities

### Filesystem Hierarchy Engine

Own FHS compatibility policy and distro-specific deviations; target RootFS profiles for Debian, Devuan and Ubuntu (minimal/headless, desktop, server/cloud, Incus/container, immutable bootc/OSTree, recovery and custom); path classification and ownership (OS package, BDFS package, administrator, generated runtime state); directory permissions, ownership, mode, symlink and mount-boundary expectations; package-install destination validation.

FHS is a compatibility baseline, not a mandate to override distro policy. Account for usr-merge, /usr ownership, /etc configuration, /var mutable state, /run volatile state, /boot and EFI boundaries, /home, /opt, /srv, /tmp, /var/tmp, /var/cache, /var/lib, /usr/local, systemd conventions and container restrictions. Do not assume every target has separate /bin, /sbin or /lib trees.

### Directory Tree Engine

Own deterministic repository and target-tree inventory; expected-vs-actual comparison; directory/file/symlink metadata validation; generation under an explicit staging root; migration planning and consumer/reference mapping; dry-run, idempotency, conflict detection, audit trail and rollback metadata.

Reject path traversal, unsafe symlink escapes, unexpected mount crossings and ambiguous ownership. Destructive operations require an explicit target root and reviewed plan. Read-only inventory is the default.

## Dependency direction

BDFS policy and versioned manifests feed FHE and DTE. FHE provides RootFS profiles and path ownership. DTE provides inventory, diff, staging and migration. DTE may consume FHE expected-path and ownership policy when validating a staged RootFS; FHE must not depend on DTE internals. Both expose versioned contracts to packaging, setup, boot integration and CLI. BTRFS storage topology remains a separate model with explicit adapters.

## Initial repository directory audit

This is a first-pass classification from the current default-branch tree, not permission to move files. Full consumer mapping is required before migration.

| Current path | Observed responsibility | Recommendation |
|---|---|---|
| .github/, .devcontainer/, .ona/, .ota/, .reuse/ | GitHub automation, dev environments, agent/OTA/reuse metadata | Keep as platform/tooling metadata; document ownership |
| kernel/ | BDFS out-of-tree kernel module and Kbuild | Keep; kernel contract tracked separately in issue #156 |
| boot/ | Dracut, initramfs hooks/scripts, systemd generator, installer | Keep; validate install destinations via FHE |
| lkm/ | Embedded Python Linux Kernel Manager | Keep temporarily; resolve canonical ownership against standalone LKM |
| lfs/ | Go Git LFS lifecycle adapter for BDFS | Keep; document acronym (not Linux From Scratch) |
| userspace/ | CLI and daemon areas | Keep; map interfaces against cmd/ and other entrypoints |
| cmd/ | Go command implementation, including GitLab-enhanced commands | Keep; determine canonical Go CLI ownership |
| src/ | TypeScript/JavaScript agent, engine, providers, SDK, MCP and tools | Keep as its own runtime; document relationship with myclaw/ and bin/ |
| myclaw/ | Separate agent/runtime tree with commands, providers and tests | Audit overlap with src/; do not merge based on naming alone |
| tools/ | Autosnap, pin helper, home-directory and setup/health utilities | Keep; classify by CLI/admin/service role |
| integrations/ | BDFS adapters and upstream submodules (bootc, IncusOS, OSTree, Dev Containers, etc.) | Keep; maintain contracts and submodule provenance |
| vendor/ | Vendored Book Engine, Infrastructure Dashboard and Unified Agnostic API | Keep distinct from first-party source; record upstream/version/license |
| packaging/ | Desktop entry and systemd service definitions | Keep; FHE validates final destinations |
| ci/ | Runner config, Incus profile and host setup docs | Keep; distinguish CI from product runtime config |
| configs/, config/ | Configuration files in two roots | Audit overlap and define canonical ownership before consolidation |
| doc/ | User/admin/developer documentation and man pages | Keep; consider gradual migration to docs/ only after link/reference audit |
| include/, proto/ | C headers/UAPI and protocol definitions | Keep; distinguish generated from hand-maintained files |
| scripts/ | Project automation and helper scripts | Keep; classify by lifecycle and map references before moves |
| services/ | Service-related source/configuration | Keep; map relationship to packaging/ and boot/ |
| environments/ | Environment/supervisor/workspace components | Keep; define boundary with CI and RootFS profiles |
| abstraction/, bandwidth/, ipfs/ | Specialized subsystems/adapters | Keep pending ownership and dependency mapping |
| bin/ | Executable entrypoints (currently includes eggs-ai.js) | Keep stable launchers only; implementation belongs to owning package |
| tests/, test/ | Test suites in two roots | Audit language/tool conventions; consolidate only after reference mapping |
| examples/ | Example configurations and usage | Keep; distinguish fixtures from production profiles |
| build/ | Build artifacts or build-related directory where present | Generated outputs normally ignored; confirm build contract |

The README architecture tree is not synchronized with the observed repository tree. DTE should eventually generate or validate this inventory to prevent documentation drift.

## Proposed logical source-tree direction

This is a logical ownership map, not an immediate bulk rename. Existing public paths remain supported during migration.

- .github/: GitHub workflows, templates and automation
- docs/: future canonical docs root; migrate from doc/ gradually
- profiles/filesystem/: FHE target RootFS profiles
- profiles/tree/: DTE repository/target tree manifests
- schemas/: versioned manifest schemas
- packaging/: distro packages, service and desktop metadata
- kernel/, boot/: kernel module and boot/initramfs integration
- userspace/, cmd/: daemon and user-facing CLI (ownership boundaries to be mapped)
- lkm/, lfs/: kernel lifecycle and Git LFS adapters
- integrations/, tools/: ecosystem adapters and utilities
- src/, myclaw/: distinct agent runtimes pending overlap audit
- vendor/: vendored upstream components
- configs/: canonical runtime/service configuration after config/ audit
- ci/, include/, proto/, scripts/, services/, environments/, examples/
- tests/: possible unified test root after safe migration

Final names and placement must be decided from consumer/reference data, package conventions and language ecosystem norms. Do not force all language sources into generic src/ or move installable files into repository directories named after FHS locations.

## Manifest and safety contract

Each profile/manifest is versioned and declares schema version, profile identifier, target distribution/release/architecture/deployment type, explicit target root (required for writes; never default to /), expected paths and object metadata, ownership/package ownership, mutable/immutable classification, symlink and mount-boundary policy, provenance and generated-file status.

Expose inspect, validate, diff, plan, apply and rollback as separate stages. Apply requires an explicit staging root and validated plan. Default CI is read-only or writes only to disposable temporary roots.

## Implementation sequence

1. Inventory tracked paths and references in workflows, Makefiles, imports, packaging, submodules, docs, scripts and tests.
2. Publish ownership matrix and approve target tree; no moves in this phase.
3. Implement read-only DTE inventory/tree diff and FHE schema/profile validation.
4. Implement dry-run generation into disposable target roots and validate package install manifests.
5. Migrate low-risk paths in small PRs with compatibility shims and reference checks.
6. Validate Debian, Devuan, Ubuntu, minimal, desktop, server, Incus/container and immutable profiles.

## Safety boundaries

No engine or CI job may write to the running host's /, /usr, /etc, /boot, EFI/NVRAM, mounted production RootFS or live BTRFS subvolumes. No bootloader mutation, module installation, reboot or kexec is part of repository-structure work. BTRFS destructive operations remain under their existing explicit lifecycle controls.

## Related architecture

- Kernel stack boundaries, PR #157: https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/pull/157
- FHE/DTE implementation and repository audit, issue #160: https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/160
- FHS overview: https://en.wikipedia.org/wiki/Filesystem_Hierarchy_Standard
