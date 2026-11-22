# Distro conversion plan manifest v1

This schema describes a **read-only plan**, not an executable migration recipe. The initial implementation boundary is discovery and reporting against disposable images or explicitly identified BDFS workspaces.

## Contract

- `mode` is fixed to `plan-only`; no manifest can authorize a live-root commit.
- `host_mutation` and `automatic_commit` are fixed to `false`.
- Network access defaults to disabled.
- Snapshot and independently tested recovery are mandatory prerequisites for any future staging/deployment capability.
- Actions are descriptive and must remain `proposed`, `blocked` or `not-run` until an independently implemented and tested executor exists.
- The schema records source and target distribution, release, architecture, package manager, libc, init, boot mode, mount layout, blockers and provenance.
- Secrets, credentials, private keys and host-specific sensitive values must never be placed in manifests.

## Explicitly out of scope

No partitioning/formatting, bootloader or NVRAM edits, kernel/firmware replacement, user deletion, SSH/password changes, secret migration, package installation into the running host, or live-root replacement.

## Ownership

- BDFS: isolated workspace/rootfs staging, snapshots, artifact integrity, provenance and recovery primitives.
- KPort: target-native package/build/dependency adapters.
- kde-neon-editions: KDE stack composition and image-level validation.

This is a schema/documentation foundation only. It does not claim the BDFS snapshot/rollback APIs have been audited or that a converter/executor exists.
