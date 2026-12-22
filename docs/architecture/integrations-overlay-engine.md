# BDFS Integrations Overlay Architecture

## Purpose

BDFS integrations need both upstream provenance and a first-class place for BDFS-specific changes. The Integrations Overlay Engine defines that contract.

Each registered integration has an upstream Git submodule and a BDFS-owned overlay directory. The submodule is the immutable source reference; the overlay is the adaptation surface consumed by BDFS. They are related by a registry entry, not by assuming that a submodule checkout is itself safe to edit.

## Data flow

```text
Upstream repository
      |
      v
Git submodule at pinned commit
      |
      v
Isolated staging snapshot
      |
      v
Three-way comparison / conflict report
      |
      v
Explicit reconciliation
      |
      v
BDFS overlay directory
      |
      v
BDFS integration, build and packaging workflows
```

A pin update is accepted only together with overlay provenance identifying the upstream URL, old and new commit IDs, reconciliation result, and resulting overlay revision.

## Registry

`integrations/overlay-registry.json` is the source of truth for integration names, upstream URLs, submodule paths, overlay paths, pins, and synchronization policy. Its pins match the Gitlink entries on the repository's `main` branch at introduction time.

## Conflict policy

The engine must never use blind recursive copy, `rsync --delete`, force checkout, or an implicit overwrite to update an overlay. It must distinguish:
- upstream-only changes, eligible for staged import;
- BDFS-only changes, retained as overlay work;
- overlapping changes, blocked pending explicit reconciliation;
- upstream removals, represented as proposed removals and never applied automatically.

## Current implementation boundary

The initial Python implementation validates the registry and produces a deterministic plan only. It does not access the network or mutate a worktree. Automated materialization, diffing, reconciliation, and pin commits are future stages requiring dedicated isolated tests and review. This proposal does not relocate existing Gitlinks or alter existing integration payloads.
