# BDFS Native Runner: Integration Directory and Self-Transfer

## Purpose

The Native Runner's integration-directory capability discovers every top-level entry under `integrations/`, classifies it, and uses versioned adapter descriptors to build offline self-export and self-import plans. The runner is itself represented by the same immutable source identity and verification requirements as any other BDFS artifact.

The initial implementation is deliberately a **read-only contract and planner**. It does not produce an archive, copy files, mount an image, execute an integration, import into Incus/OSTree/bootc/container runtimes, publish, deploy, or change the host.

## Discovery model

`scripts/bdfs-native-runner.py discover` reads the local directory and `.gitmodules` metadata without invoking Git or fetching upstream repositories.

Entries are classified as:

| Kind | Meaning | Transfer treatment |
|---|---|---|
| `native-adapter` | Local BDFS adapter with `bdfs-integration.json` | Manifest is read; operations remain unverified until independently qualified |
| `upstream-submodule` | Entry declared in `.gitmodules` | Preserve canonical URL/reference; do not recursively vendor or execute |
| `integration-tool` | Local tool/code without an adapter descriptor | Manifest required before admission |
| `unknown` | Unrecognized or unsafe entry | Fail closed; no import/export admission |

The four current script adapters (bootc, Dev Container, IncusOS and OSTree) now have descriptors. They record operations described by their existing documentation, but set `execution_policy` to `disabled` and qualification to `unverified`. This is not evidence that every operation is safe, supported on every host, or round-trip equivalent.

New integrations are discovered automatically. A new entry is not automatically trusted: it must add a reviewed `bdfs-integration.json`, satisfy schema and path checks, and pass independent capability/compatibility qualification before future import/export implementations can admit it.

## Self-export and self-import

The planner emits a versioned plan pinned to a full 40- or 64-character source object ID:

- **Self-export** describes a reproducible source bundle containing the Native Runner and eligible integration metadata. Upstream submodules remain immutable source references rather than recursively copied source trees.
- **Self-import** validates the inventory envelope and produces a staging recommendation. Imported scripts, hooks, container entrypoints and other content remain inert.
- Both plans list blocked/unverified entries and explicitly report that no writes, mounts, commands or publication occurred.

The runner must not trust its own manifest simply because it generated it. A later materialization implementation must independently verify the source revision, content digests, schema, provenance, license metadata, and compatibility before any separately authorized staging or activation.

## Safety and ownership

- BDFS owns artifact metadata, source identity, integrity, adapter capability declarations and validation.
- FSA owns cross-repository operation identity, sequencing, authorization, provider execution and evidence lifecycle.
- Incus, OSTree, bootc and container runtimes retain their native lifecycle semantics behind adapters.
- No credentials or secret values belong in portable manifests.
- Unknown, missing, stale or unqualified metadata fails closed.
- Import/export execution, mounting, activation, publication, deployment and mirror propagation remain separate, explicitly authorized stages.

## Commands

```sh
python3 scripts/bdfs-native-runner.py discover --root . --inventory-id bdfs-integrations-main --output /tmp/integrations.json
python3 scripts/bdfs-native-runner.py plan-export --inventory /tmp/integrations.json --revision <full-commit-sha> --output /tmp/native-runner-export-plan.json
python3 scripts/bdfs-native-runner.py plan-import --inventory /tmp/integrations.json --revision <full-commit-sha> --output /tmp/native-runner-import-plan.json
```

These commands only write the explicitly requested report files. They do not write under `integrations/`, run adapters, or perform transfer operations.

## Relationship to existing work

This implements a focused Native Runner slice of [BDFS #50](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/50), the shared Environments/Integrations artifact-flow contract. It complements the existing directory-tree inventory and manifest validation rather than replacing them.
