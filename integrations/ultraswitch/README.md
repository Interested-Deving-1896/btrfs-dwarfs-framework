# UltraSwitch Integration

BDFS-side integration for preparing and preserving explicitly selected local
data trees as BDFS workspaces before a future UltraSwitch migration.

## Upstream and downstream

- Upstream: [seanpm2001/UltraSwitch](https://github.com/seanpm2001/UltraSwitch)
- Downstream working fork: [Interested-Deving-1896/UltraSwitch](https://github.com/Interested-Deving-1896/UltraSwitch)

The downstream repository is currently a fork of the upstream project. Keep
upstream provenance and licensing intact; do not treat the fork as an
independent implementation or silently diverge it.

## Current upstream readiness

The inspected upstream tree contains an early Ubuntu 20.04 client prototype.
That client labels transfer functionality as unavailable/not functional and
contains Python syntax/logic defects. The repository's broad platform goals
(Android, iOS, Linux, macOS, Windows, BSD and Haiku) must not be mistaken for
verified platform support.

For that reason this BDFS integration currently provides a **staging bridge**,
not a production device-transfer engine. It does not copy UltraSwitch source
code into BDFS and does not claim to implement device discovery, transport,
encryption, backup formats, restore, or cross-platform compatibility.

## What this integration provides

| File | Purpose |
|---|---|
| `bdfs-ultraswitch.sh` | Explicit, dry-run-first bridge to create a BDFS workspace from a selected local directory |

The bridge uses the documented `bdfs dev create NAME --source DIR` workspace
interface. It never chooses a source directory automatically.

## Install

```bash
install -m 755 bdfs-ultraswitch.sh /usr/local/bin/bdfs-ultraswitch
```

## Usage

Plan a staging operation first (default; no changes):

```bash
bdfs-ultraswitch stage --source "$HOME/Documents" --name phone-migration
```

After reviewing the exact source and target, explicitly create the BDFS
workspace:

```bash
bdfs-ultraswitch stage \
  --source "$HOME/Documents" \
  --name phone-migration \
  --apply
```

List existing BDFS workspaces:

```bash
bdfs-ultraswitch status
```

The source is not deleted or modified by this bridge. A workspace creation
may consume substantial storage; check available BTRFS capacity first.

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

The later transport/restore stages are intentionally not implemented until
UltraSwitch has a working, reviewed transfer protocol and stable backup
format. A future implementation should require explicit source and
destination consent, encryption in transit and at rest, integrity manifests,
restore previews, path traversal/symlink defenses, exclusion policies for
secrets and credentials, and recoverable failure handling.

## Safety boundaries

- Dry-run is the default; `--apply` is required to create a workspace.
- Only an explicitly supplied, existing directory is accepted.
- Symlink source roots and the filesystem root are rejected.
- Workspace names are restricted to a conservative character set.
- No automatic device discovery, network access, upload, restore, deletion,
  credential collection, or background service is performed.
- No data is sent to the upstream or downstream UltraSwitch repository.
- The integration does not make unsupported platform-compatibility claims.

## Dependencies

- `bdfs` — btrfs-dwarfs-framework workspace CLI.
- Bash 4+.

## Licensing

UltraSwitch upstream is GPL-3.0. This BDFS bridge is a separately authored
integration wrapper; retain the upstream project's license and attribution
when working with or redistributing UltraSwitch itself. Review license
compatibility before combining or distributing code across project
boundaries.
