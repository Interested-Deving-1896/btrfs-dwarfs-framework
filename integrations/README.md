# BDFS Integrations Directory

This directory contains two distinct classes of material:

1. **BDFS-owned integration adapters and tools** — local code that connects BDFS to an external system or workflow.
2. **Upstream source submodules** — pinned source references to projects that BDFS may inspect or consume. A submodule is not itself an executable BDFS adapter.

The Native Runner discovers all top-level entries automatically. Discovery is read-only: it does not fetch submodules, invoke adapter commands, follow symlinks, mount images, or modify the host.

## Current local adapters

| Entry | Adapter | Documented operations | Qualification |
|---|---|---|---|
| `bootc/` | `bdfs-bootc.sh` | workspace, commit, switch, upgrade, export, status | Unverified; execution disabled |
| `devcontainer/` | `bdfs-devcontainer.sh` | snapshot, export, import, build, up, status | Unverified; execution disabled |
| `incus-os/` | `bdfs-incusos.sh` | workspace, export, import, update, status | Unverified; execution disabled |
| `ostree/` | `bdfs-ostree.sh` | commit, publish, export, import, prune, status | Unverified; execution disabled |
| `tui/` | TUI integration code | UI/client support | Manifest required for adapter admission |
| `web/` | Web integration code | UI/client support | Manifest required for adapter admission |

The four script adapters now contain `bdfs-integration.json` descriptors. These record operations documented by the existing READMEs. They do **not** certify runtime compatibility, safe operation, lossless conversion, or import/export round-trip support. The Native Runner reports these capabilities as unverified and keeps execution disabled.

## Upstream submodules

The following entries are source references rather than BDFS adapter entrypoints:

- `ashos`
- `bootc-upstream`
- `btr-fs-git`
- `btrfs-assistant`
- `devcontainers-action`
- `devcontainers-ci`
- `devcontainers-cli`
- `devcontainers-features`
- `devcontainers-images`
- `devcontainers-spec`
- `devcontainers-templates`
- `frzr-meta-root`
- `gitlab-enhanced`
- `incus-os-upstream`
- `ostree-upstream`

Canonical source URLs are recorded in `.gitmodules`. Discovery preserves those references; it does not recursively vendor or execute upstream content.

## Adding a future integration

Every new entry is discovered automatically. To make a local adapter eligible for future capability qualification, add a reviewed `bdfs-integration.json` descriptor in its directory. The descriptor must identify the adapter, a repository-relative entrypoint, declared operations, execution policy, and qualification state. Keep execution disabled until a separate review and test process establishes safe behavior.

An entry without a valid descriptor remains visible but blocked from transfer admission. Unknown entries fail closed. See [Native Runner integration directory and self-transfer](../docs/native-runner-integration-directory.md).

## Shared contract

The directory participates in [BDFS #50](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/50), which defines the shared bidirectional artifact/workspace contract between `environments/` and `integrations/`. The Native Runner provides discovery and offline self-transfer planning; it does not replace adapter-specific native semantics.
