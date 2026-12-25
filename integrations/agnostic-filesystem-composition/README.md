# BDFS Agnostic Filesystem Composition Adapter

BDFS is the execution and qualification owner for the federated Agnostic Filesystem Composition Engine. KPort publishes the canonical contract; FSA governs source pins and synchronization; BDFS implements isolated filesystem qualification and lifecycle evidence.

## Backends

- **pkgfs** composes immutable, read-only package roots. BDFS must verify that every input root is a staged immutable artifact and preserve first-root-wins duplicate-file precedence. It must never expose a writable package union.
- **mergerfs** composes paths with configurable branch selection and creation policies. BDFS must treat every writable policy as a separate capability and constrain it to disposable guest storage. Do not describe it as OverlayFS: mergerfs does not provide whiteouts.

Pinned sources:
- pkgfs fork commit: `60835cf20307681c6d7bbb3047b27017ac776f2d` (GPL-2.0; unsigned; upstream andrewchambers/pkgfs).
- mergerfs fork commit: `b302cc7d5e818a1918b1394be9b2561b678cc38e` (ISC stated by LICENSE and Debian copyright; GitHub classifier says NOASSERTION; unsigned; upstream trapexit/mergerfs).

## Required BDFS responsibilities

1. Resolve only digest-addressed staged artifact roots; reject host paths and caller-selected arbitrary directories.
2. Qualify guest kernel, architecture, FUSE ABI, mount options and required filesystem features independently for each backend.
3. Create mounts only inside a verified disposable Incus VM and a dedicated mount namespace.
4. Run non-root, bounded, deny-by-default workloads. Do not pass through host devices, host filesystems, Incus sockets, credentials or signing keys.
5. Record mount lifecycle, backend binary digest, source commit, schema revision, policy digest, input digests, output inventory and cleanup result.
6. Quarantine outputs; never treat a caller-generated JSON report as authenticated host evidence.

## Non-goals

This adapter does not implement package dependency resolution, package transaction semantics, a host-wide mount service, or FSA source governance. It does not make the existing privileged BDFS container profile acceptable for untrusted code.

## Contract and qualification

The canonical schema is KPort's versioned contract at schema commit `bc09a67e488aec23c6a61cb90d89803632501bc7`. This copy is a consumer snapshot and must remain byte-identical to that revision. Do not silently edit the copy; schema changes originate in KPort and propagate through reviewed immutable pins.

Current implementation is contract documentation and structural tests only. No FUSE mount, build, package install, kernel qualification or host attestation has been performed. Mount execution remains disabled until a separately verified disposable Incus VM and authenticated host broker exist.
