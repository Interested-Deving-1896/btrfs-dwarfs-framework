# Penguins-Eggs artifact integration (design contract)

This integration defines the boundary between [Penguins-Eggs](https://github.com/Interested-Deving-1896/penguins-eggs-integrations) and BTRFS+DwarFS Framework (BDFS).

**Status: design / metadata only. No executable adapter is included yet.**

## Responsibility boundary

- **Penguins-Eggs** remains responsible for distribution detection, remaster configuration, ISO production, and product-specific validation.
- **BDFS** remains responsible for filesystem workspaces, snapshots, content-addressed integrity evidence, and DwarFS archival.
- **penguins-eggs-integrations** owns generation-neutral integration contracts and the GME inventory. BDFS is a separate consumer; it must not import or execute GME adapter entrypoints.
- **The host/orchestrator** owns authorization, destination selection, conflict handling, and lifecycle decisions.

BDFS is an artifact-preservation backend, not an Eggs command runner or remaster engine. Neither project should become a hidden dependency of the other.

## Intended artifact lifecycle

The proposed flow is deliberately staged:

1. **Discover** completed Eggs artifacts from an explicitly supplied output directory. Discovery is read-only and must not infer that an arbitrary ISO is safe to import or boot.
2. **Validate** the artifact path, regular-file status, size limits, and expected format. Record the Eggs generation/version and source provenance when the host can establish them; unknown values remain unknown.
3. **Stage** a copy into a dedicated BDFS workspace selected by the caller. Do not move or delete the source ISO.
4. **Verify** the staged bytes against a SHA-256 digest calculated before and after the copy. A mismatch aborts the operation and preserves the source.
5. **Snapshot/archive** only after explicit confirmation. A later implementation may use existing BDFS workspace and DwarFS capabilities, but the exact command/API mapping must be verified against the supported BDFS release before it is automated.
6. **Report** the artifact path, byte size, SHA-256, source metadata, BDFS workspace/snapshot identity, and each completed lifecycle state.

No step in this design boots an ISO, deploys an OS, changes a bootloader, publishes an artifact, or contacts a remote registry.

## Required contract before implementation

A future adapter must define and test:

- a stable artifact record (kind, absolute path, size in bytes, SHA-256);
- explicit source and destination paths, with no implicit /home/eggs, /var/lib/bdfs, or user-specific defaults;
- safe handling of spaces, symlinks, non-regular files, path traversal, collisions, interrupted copies, and insufficient storage;
- idempotent staging keyed by the verified digest, without overwriting an unrelated workspace;
- provenance fields for Eggs version, generation, distribution identity, and source revision, with unknown values represented explicitly;
- read-only discovery separated from filesystem mutation;
- dry-run output and a preview of all writes before staging;
- a user-confirmed staging boundary and a separately confirmed snapshot/archive boundary;
- rollback/cleanup limited to newly created staging data, never the caller's source artifact;
- tests using temporary directories and synthetic fixture files, not real system images.

The adapter must not call eggs produce, eggs kill, package managers, privileged setup commands, boot/deploy tools, or network publication services. Those are outside the artifact-preservation boundary.

## Current compatibility assessment

| Capability | Status | Reason |
|---|---|---|
| Discover completed ISO artifacts | Planned / read-only | Source directory and artifact ownership must be supplied explicitly. |
| Preserve ISO in a BDFS workspace | Planned / requires validation | The exact supported BDFS workspace API and lifecycle contract must be verified before implementation. |
| SHA-256 integrity evidence | Required | Must be computed and rechecked around staging. |
| DwarFS archival | Planned / requires validation | No Eggs-specific archive adapter or tested command mapping is included here. |
| Remaster execution | Out of scope | Owned by Penguins-Eggs. |
| Boot, deploy, publish, or mirror | Unavailable / separately governed | Not part of this integration and never implicit. |

## Workspace-name safety boundary

The inspected BDFS `main` implementation currently interpolates workspace names into `BDFS_STATE_DIR` paths without validating them as single path components. Workspace creation writes metadata before backend setup, and `drop` recursively removes the computed workspace directory. A host integration must therefore generate or validate a strict allowlisted name and must not pass untrusted names until the separate [BDFS workspace-name hardening PR #297](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/pull/297) is independently reviewed and merged. The proposed hardening is not assumed to be present in the current base branch.

## Current implementation state

This directory is documentation only. It does not install files, add a Make target, invoke BDFS, or change either product. The corresponding GME GUI and generation inventories are being developed in the separate integrations repository; their metadata does not grant BDFS execution authority.

## References

- [penguins-eggs-integrations](https://github.com/Interested-Deving-1896/penguins-eggs-integrations)
- [BDFS architecture](../../doc/architecture.md)
- [BDFS Dev Container integration](../devcontainer/README.md)
- [BDFS OSTree integration](../ostree/README.md)


## Verified BDFS workspace interface (source inspection)

The current BDFS `main` implementation has now been inspected at the command and backend level:

- `bdfs dev create --name NAME --source PATH --backend btrfs|overlay|dwarfs` creates a managed workspace. The backend implementation requires `PATH` to be a directory (`[[ -d "$source" ]]`), so an ISO file cannot be passed directly as the workspace source.
- The BTRFS backend requires a BTRFS filesystem and creates a snapshot or subvolume.
- The overlay backend bind-mounts the source as a read-only lower layer, mounts a tmpfs or caller-provided upper layer, and mounts an overlayfs merged view.
- `bdfs dev demote NAME --compression ALGO --keep` uses `mkdwarfs` to create `$BDFS_STATE_DIR/NAME/NAME.dwarfs`. Without `--keep`, the backend workspace is torn down after demotion.
- `bdfs dev drop` removes the managed workspace; optional OSTree commit/publish operations write repository state and can deploy a new boot target.
- The Dev Container integration's export/import helpers are container-image operations; they do not define a generic ISO-file import contract.

This resolves part of the API-discovery question but not the artifact adapter itself. A safe future ISO workflow would first need a host-controlled staging directory, copy the caller's ISO into that directory without moving the source, verify the copy by SHA-256, and only then create a BDFS workspace from the directory. The host must also own workspace naming, cleanup, and explicit confirmation before DwarFS demotion. No such copy, workspace creation, or demotion is implemented by this PR.

These findings supersede the earlier uncertainty about the exact workspace command syntax, but they do **not** establish a safe single-file import API or make workspace lifecycle operations suitable for automatic invocation.
