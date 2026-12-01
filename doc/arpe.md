# ARPE — Agnostic Release Pipeline Engine

## First implementation slice: read-only Cargo planner

ARPE is the Rust-only release path from an immutable Cargo source snapshot to a
verified BDFS blended-namespace artifact. “Agnostic” describes forge, CI,
host-distribution and release-transport neutrality; it does not widen the
language boundary beyond Rust.

This initial slice adds `scripts/arpe-inspect.py`, a deterministic,
read-only planner. It inventories Cargo workspace manifests, lockfile and
toolchain declaration; hashes the inspected inputs; requires an explicit
target triple; and reports missing or insufficiently pinned inputs as
blockers. It emits JSON to stdout and never writes into the source tree.

## Explicit non-capabilities

The planner does **not** run Cargo, execute build scripts or procedural macros,
resolve dependencies over the network, allocate a runner, create an artifact,
mount a filesystem, modify a BDFS namespace, sign, publish, deploy, or mirror.
A “ready-for-build-qualification” plan means only that the inspected metadata
passed this first planning gate. It is not proof that a target can compile,
link, run, or be supported by BDFS.

## Ownership boundaries

- BDFS #74 remains the canonical build workspace, sandbox, builder, artifact,
  provenance and verification foundation.
- ARPE adds Rust/Cargo-specific inspection, release policy and stage evidence.
- BDFS blend export uses the existing Btrfs writable upper and DwarFS
  read-only lower semantics; the planner does not mount or mutate either.
- FSA #1295 orchestrates authorized source/job lifecycle and evidence
  correlation; it does not become a second compiler or artifact store.
- KPort owns conventional OS/application package generation and package-manager
  semantics.

## Next gates

1. Add schema fixtures for the ARPE plan and versioned release manifest.
2. Connect this planner to the BDFS #74 job/recipe interface after that
   interface is audited and stabilized.
3. Add an offline fake-builder contract test and immutable artifact fixture.
4. Add a temporary blended-namespace export verifier for content and supported
   metadata, without privileged host mounts.
5. Integrate FSA orchestration and KPort handoff through their existing
   contracts.
6. Only then qualify real Rust target/toolchain adapters. Signing, publication,
   promotion and deployment remain separately authorized stages.
