# ARPE BDFS Job and Fixture Artifact Contract v1

## Purpose and ownership

This contract is the next offline implementation stage for BDFS #74 and ARPE #205. It defines the immutable job intent and artifact evidence shape that a future FSA adapter and BDFS builder can share.

- FSA owns forge-neutral source identity, authorization, orchestration and evidence correlation.
- KPort owns package identity, source admission, backend semantics and target/package policy.
- BDFS owns isolated build execution, toolchain/recipe resolution, artifact creation, provenance and BDFS-native export.
- Rust ARPE coordinates the release-specific policy and typed handoff; it does not replace the BDFS builder.

## v1 is deliberately fixture-only

The KPort source manifest's `resolved_commit` and `resolved_tree` map directly to BDFS `source.commit` and `source.tree_sha`; the receiving adapter computes `source_manifest_sha256` over the exact `arpe-release.json` bytes. `fixtures/arpe/kport-release-manifest-v1.json` and `build-job-valid-v1.json` provide a cross-project fixture whose digest is checked byte-for-byte by the tests. The current v1 contract accepts only `mode=fake-builder-contract` with `execution_authorized=false`. It requires:
- exact 40- or 64-character Git commit and tree IDs plus a SHA-256 of the exact KPort source-manifest bytes;
- a versioned recipe and recipe digest;
- a complete target tuple (triple, OS, architecture, ABI and libc);
- a named/versioned toolchain with digest;
- fixture-only isolation with network, secrets and host writes disabled;
- explicit positive resource limits.

The validator rejects live execution modes. It does not allocate a sandbox, run Cargo, execute build scripts/procedural macros, contact a provider, resolve dependencies, or write into a BDFS namespace.

## Fake builder

`scripts/arpe_contract.py` provides an offline fake builder for tests only. It inventories a synthetic source directory, derives a deterministic inventory digest, writes a fixture JSON output into a test temporary directory and emits a versioned artifact manifest. The manifest is explicitly marked:
- `builder.kind=fake`;
- `qualification.status=fixture_only`;
- `release_eligible=false`;
- `signing=not_performed`;
- `publication=not_performed`.

Verification checks exact output-file membership, size and SHA-256. Symlinks, special files, unsafe relative paths, tampered bytes and extra outputs fail closed. The fake output is not a compiled binary and cannot be promoted as a release artifact.

## Files

- `schemas/arpe/build-job-v1.schema.json` — job intent schema.
- `schemas/arpe/artifact-manifest-v1.schema.json` — fixture artifact schema.
- `fixtures/arpe/build-job-valid-v1.json` — pinned, non-executable job fixture.
- `fixtures/arpe/artifact-manifest-valid-v1.json` — schema-valid, non-release fixture manifest.
- `scripts/arpe_contract.py` — offline validators, inventory and fake-builder verification.
- `tests/test_arpe_contract.py` — negative and fake-builder conformance tests.

## Future gates

This contract does not claim that the current BDFS daemon implements a build executor. Before a real build adapter exists, BDFS #74 must define and test the disposable sandbox lifecycle, recipe/toolchain registry, job submit/status/logs/cancel interface, resource enforcement, dependency/network policy, artifact persistence and post-build verification. The existing BTRFS/DwarFS `mkdwarfs` export path is filesystem image compression, not source compilation.

Future schema versions may add an explicitly authorized execution mode only after #1011 authorization binding, sandbox isolation, immutable job identity, idempotency, postcondition verification, artifact provenance/SBOM/license evidence and independent review are accepted. No live dispatch, build, signing, publication, deployment or mirror propagation is authorized by this fixture-only PR.
