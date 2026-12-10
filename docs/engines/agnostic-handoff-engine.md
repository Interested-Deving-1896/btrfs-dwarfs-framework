# BDFS Agnostic HandOff Engine

## Purpose and dependency

BDFS is the trusted artifact consumer and quarantine-staging boundary. UAAPI owns the canonical v1 envelope at `schemas/agnostic-handoff/v1/handoff.schema.json`. Pin the reviewed UAAPI schema revision/digest until it is released; do not assume it exists on UAAPI `main` before merge.

## Canonical schema pin

UAAPI schema revision: `f65b1fa817ed1caf7f11d2d39d697bc16f626b8d`; schema blob SHA-1: `169b61162e462c17b7e38dd52462bb395c0d775b`. This is a proposed revision on UAAPI's open draft PR, not a released or merged dependency. Do not consume an unpinned `main` copy.

## Implemented safe slice

`python3 scripts/agnostic_handoff_stage.py --envelope handoff.json --artifact payload.bin` performs offline envelope identity/version, approval-evidence, source-file, size, and SHA-256 checks without writing anything.

To stage a verified copy into an existing isolated directory, explicitly add `--stage --quarantine /path/to/existing/quarantine`. Staging refuses symlink sources/directories, non-plain filenames, mismatched bytes, and replay/overwrite destinations. It creates a temporary file in the quarantine directory, fsyncs it, rechecks digest and size, then links it into the final name without overwriting. It never activates or consumes the artifact.

The embedded approval reference is evidence only; it does not authenticate the sender or replace the receiving system's trusted authorization check. Use this utility only with a disposable, operator-controlled quarantine directory until the trusted policy integration is implemented.

## Lifecycle and safety

The intended lifecycle is `pending → validated → staged → accepted`, with rejected/expired/failed terminal outcomes. The current implementation validates and optionally stages; it does not persist lifecycle state, resolve remote locators, manage capacity quotas, or expose accepted artifacts to a blended namespace.

Staging is not activation. No install, package-manager operation, mount activation, service start, initramfs update, boot configuration, kernel/module load, or filesystem mutation outside the explicitly supplied quarantine directory is performed.

## Remaining work

Add trusted identity and #1011 policy verification, bounded capacity/time controls, durable replay and cleanup records, namespace mapping, artifact retention/rollback, and integration with the BDFS blended namespace consumer. Privileged loop-device/mount integration tests remain excluded from this unprivileged test tier.
