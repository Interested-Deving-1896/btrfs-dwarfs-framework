# Agnostic Atomic Directory Engine (AADE)

**Status:** initial BDFS-owned implementation foundation. **Tracking:** [BDFS #298](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/298), coordinated by [FSA #1630](https://github.com/Interested-Deving-1896/fork-sync-all/issues/1630).

## Purpose

AADE provides a reusable, descriptor-anchored operation for creating a directory and retaining a handle to the exact directory created. Its Linux adapter uses the Linux 7.5 VFS create-and-open interface when the selected kernel and filesystem actually support it.

The feature closes a time-of-check/time-of-use race in the former two-step `mkdir()` then `open()` sequence. It is not merely a convenience wrapper and is not equivalent to ordinary directory creation.

## Linux operation

The adapter calls descriptor-relative `os.open(name, O_CREAT | O_DIRECTORY | O_EXCL, mode, dir_fd=parent_fd)`. `O_EXCL` is mandatory. On success, the returned descriptor pins the created directory identity; subsequent metadata checks and operations should use that descriptor rather than re-resolving the pathname.

Expected outcomes include:

- `created_atomic`: the one-shot operation succeeded and descriptor metadata checks passed.
- `already_exists`: the child entry already exists; it is not opened or reused.
- `unsupported`: the kernel/runtime or selected filesystem does not support the atomic operation.
- `permission_denied`, `invalid_request`, `io_error`, or `verification_failed`: explicit failure states.

Linux 7.5 does not imply universal filesystem support. The adapter does not infer capability from a version string and does not fall back to `mkdir()` followed by `open()`. `EINVAL` for the validated flag combination and `EOPNOTSUPP`/`ENOTSUP` are represented as unsupported. A future degraded mode, if ever added, must be separately named and explicitly authorized; it must never be called atomic.

## Project ownership

- **BDFS:** canonical filesystem contract and Linux adapter, alongside FHE/DTE.
- **FSA:** cross-project registration, dependency/evidence and authorization coordination.
- **UAAPI:** filesystem API/CLI adapter.
- **Agnostic-Unified-AI-Agent-Framework:** typed tool adapter; agent intent does not authorize writes.
- **Made-To-Last-Infrastructure:** explicit staged-provisioning consumer.
- **LKFM:** isolated kernel workspace/artifact-staging consumer; LKF and LKM retain their respective build and lifecycle ownership.
- **liqxanmod**, **liquorix-unified-kernel**, **xanmod-unified-kernel:** thin consumers through LKFM/shared contracts, not duplicate low-level engines.

## Relationship to BDFS FHE/DTE

FHE defines where installed-system objects belong and which policies apply. DTE inventories, compares, validates and plans directory trees. AADE supplies a low-level atomic create-and-open primitive. It does not replace either engine or merge repository/source trees, installed RootFS hierarchies, BTRFS topology, kernel source trees and build outputs into one namespace.

## API

The Python entry point is `scripts/bdfs-atomic-directory.py:create_directory_at(parent_fd, name, mode, expected_uid=..., expected_gid=...)`.

It returns `(directory_fd, result)`. The caller owns and must close a successful descriptor, using `close_directory()` or `os.close()`. The JSON result deliberately omits the live descriptor number; it records status, mechanism and verified device/inode/mode/owner metadata.

The parent descriptor must already refer to the intended directory. The child name must be exactly one component. Permission bits are limited to `0000`–`0777`. No recursive path creation, arbitrary path traversal, privilege escalation, implicit chmod/chown, or degraded fallback is provided.

## Validation

Unit tests exercise the required flag combination, result classification, path validation, unsupported-kernel/filesystem behavior and descriptor identity. A conditional real-kernel probe runs only in a disposable temporary directory. Ordinary CI can test the contract without claiming that its host kernel/filesystem supports Linux 7.5.

## Safety

This implementation is a library primitive, not permission to provision a live system. Integrations must supply an explicit staging root and enforce their own authorization at the writer boundary. No writes to live RootFS/BTRFS, host system directories, kernel installation paths, bootloader/EFI/NVRAM, package repositories or production infrastructure are in scope.
