# UltraSwitch Integration

BDFS-side integration for preparing explicitly selected local data trees as
BDFS development workspaces before a future UltraSwitch migration.

## Upstream and downstream

- Upstream: [seanpm2001/UltraSwitch](https://github.com/seanpm2001/UltraSwitch)
- Downstream working fork: [Interested-Deving-1896/UltraSwitch](https://github.com/Interested-Deving-1896/UltraSwitch)

The downstream repository is currently a fork of the upstream project. Keep
upstream provenance and licensing intact; do not treat the fork as an
independent implementation or silently diverge it.

## Current upstream readiness

The inspected upstream tree contains an early Ubuntu 20.04 client prototype.
That client labels transfer functionality as unavailable/not functional and
contains Python syntax/logic defects. Broad platform goals (Android, iOS,
Linux, macOS, Windows, BSD and Haiku) are not verified platform support.

This BDFS integration is therefore a **staging bridge**, not a production
device-transfer engine. It does not import or execute UltraSwitch application
code and does not implement device discovery, transport, encryption, backup
formats, restore, or cross-platform compatibility.

## What this integration provides

| File | Purpose |
|---|---|
| `bdfs-ultraswitch.sh` | Explicit, dry-run-first bridge to create a BDFS development workspace from a selected local directory |

The bridge delegates to the repository's `scripts/bdfs-dev.sh` development
workspace helper. It does not assume that `dev` is a subcommand of the
compiled `bdfs` CLI.

## Install

Install the BDFS development helper and this integration wrapper:

```bash
install -m 755 scripts/bdfs-dev.sh /usr/local/bin/bdfs-dev
install -m 755 integrations/ultraswitch/bdfs-ultraswitch.sh /usr/local/bin/bdfs-ultraswitch
```

If the helper is installed elsewhere, set `BDFS_DEV_CMD` to its executable
path. The helper's BTRFS backend requires the source to reside on BTRFS; use
its supported overlay backend for other filesystems when appropriate.

## Usage

Plan a staging operation first (default; no changes):

```bash
bdfs-ultraswitch stage --source "$HOME/Documents" --name phone-migration
```

After reviewing the exact source and target, explicitly create the workspace:

```bash
bdfs-ultraswitch stage \
  --source "$HOME/Documents" \
  --name phone-migration \
  --apply
```

List existing BDFS development workspaces:

```bash
bdfs-ultraswitch status
```

The source is not deleted by this bridge. Workspace creation can consume
substantial storage and the default BTRFS backend creates a snapshot/copy;
check capacity and backend requirements first.

## BDFS workflow and future direction

```text
User-selected source directory
          |
          v
bdfs-ultraswitch stage (dry-run)
          |
      explicit --apply
          |
          v
BDFS development workspace
          |
   inspect / verify / snapshot
          |
   BDFS export to DwarFS
          |
  separately verified artifact
          |
 future UltraSwitch transport and restore adapters
```

Transport and restore remain future work until UltraSwitch has a working,
reviewed transfer protocol and stable backup format. A future implementation
must require explicit source and destination consent, encryption in transit
and at rest, integrity manifests, restore previews, path traversal/symlink
defenses, secret-exclusion policies, and recoverable failure handling.

## Safety boundaries

- Dry-run is the default; `--apply` is required to create a workspace.
- Only an explicitly supplied, existing directory is accepted.
- Symlink source roots and the filesystem root are rejected.
- Workspace names are restricted to a conservative character set.
- No automatic device discovery, network access, upload, restore, deletion,
  credential collection, or background service is performed.
- No data is sent to either UltraSwitch repository.
- No unsupported platform-compatibility claims are made.

## Dependencies

- `bdfs-dev` — installed from BDFS `scripts/bdfs-dev.sh`.
- Bash 4+.

## Licensing

UltraSwitch upstream is GPL-3.0. This separately authored BDFS wrapper does
not incorporate UltraSwitch source. Retain upstream license and attribution
when working with or redistributing UltraSwitch itself; review license
compatibility before combining or distributing code across project
boundaries.
