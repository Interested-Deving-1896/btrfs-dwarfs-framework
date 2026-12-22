#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Descriptor-anchored atomic directory creation for supported Linux filesystems.

This module never falls back to mkdir()+open(). Callers receive the descriptor
for the directory created by the single openat-style operation, or an explicit
unsupported/degraded-free failure result.
"""
from __future__ import annotations

import errno
import os
import platform
import stat
from typing import Any

DIR_FD_OPEN_SUPPORTED = os.open in getattr(os, "supports_dir_fd", set())


def _result(status: str, *, error_number: int | None = None,
            message: str | None = None, metadata: dict[str, int] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "schema_version": "1.0",
        "engine": "agnostic-atomic-directory",
        "status": status,
        "atomic": status == "created_atomic",
        "mechanism": "linux-openat-o-creat-o-directory-o-excl" if status == "created_atomic" else "none",
    }
    if error_number is not None:
        result["errno"] = error_number
    if message:
        result["message"] = message
    if metadata is not None:
        result["directory"] = metadata
    return result


def create_directory_at(parent_fd: int, name: str, mode: int = 0o700,
                        *, expected_uid: int | None = None,
                        expected_gid: int | None = None) -> tuple[int | None, dict[str, Any]]:
    """Atomically create and open one child directory relative to parent_fd.

    On success, returns (directory_fd, result). The caller owns directory_fd
    and must close it. On failure, returns (None, result). The returned fd is
    the identity anchor; callers should use descriptor-relative operations
    rather than resolving the child pathname again.

    No mkdir()+open() fallback is performed. EINVAL from the validated
    O_CREAT|O_DIRECTORY|O_EXCL call is reported as unsupported, which covers
    kernels predating this interface. EOPNOTSUPP/ENOTSUP covers filesystems
    that cannot provide atomic directory creation.
    """
    if not isinstance(parent_fd, int) or parent_fd < 0:
        return None, _result("invalid_request", message="parent_fd must be a non-negative open directory descriptor")
    if not isinstance(name, str) or not name or name in {".", ".."}:
        return None, _result("invalid_request", message="name must be one non-empty child component")
    if "/" in name or "\\" in name or "\x00" in name:
        return None, _result("invalid_request", message="name must not contain separators or NUL")
    if not isinstance(mode, int) or mode < 0 or mode > 0o777:
        return None, _result("invalid_request", message="mode must contain permission bits only (0000-0777)")

    if platform.system() != "Linux":
        return None, _result("unsupported", message="atomic directory create-and-open requires Linux support")
    required = ("O_CREAT", "O_DIRECTORY", "O_EXCL")
    if any(not hasattr(os, flag) for flag in required) or not DIR_FD_OPEN_SUPPORTED:
        return None, _result("unsupported", message="runtime does not expose descriptor-relative atomic directory flags")

    try:
        parent_info = os.fstat(parent_fd)
    except OSError as exc:
        return None, _result("invalid_request", error_number=exc.errno, message="parent_fd is not a valid open descriptor")
    if not stat.S_ISDIR(parent_info.st_mode):
        return None, _result("invalid_request", message="parent_fd must refer to a directory")

    flags = os.O_CREAT | os.O_DIRECTORY | os.O_EXCL
    flags |= getattr(os, "O_CLOEXEC", 0)
    try:
        directory_fd = os.open(name, flags, mode, dir_fd=parent_fd)
    except OSError as exc:
        if exc.errno == errno.EEXIST:
            return None, _result("already_exists", error_number=exc.errno, message="the child entry already exists")
        unsupported = {errno.EINVAL, getattr(errno, "EOPNOTSUPP", errno.EINVAL),
                       getattr(errno, "ENOTSUP", errno.EINVAL), getattr(errno, "ENOSYS", errno.EINVAL)}
        if exc.errno in unsupported:
            return None, _result("unsupported", error_number=exc.errno,
                                 message="kernel or filesystem does not support atomic directory create-and-open")
        if exc.errno in {errno.EACCES, errno.EPERM}:
            return None, _result("permission_denied", error_number=exc.errno, message=str(exc))
        return None, _result("io_error", error_number=exc.errno, message=str(exc))

    try:
        info = os.fstat(directory_fd)
        if not stat.S_ISDIR(info.st_mode):
            raise RuntimeError("created descriptor does not refer to a directory")
        if expected_uid is not None and info.st_uid != expected_uid:
            raise RuntimeError("created directory owner does not match expected_uid")
        if expected_gid is not None and info.st_gid != expected_gid:
            raise RuntimeError("created directory group does not match expected_gid")
        actual_mode = stat.S_IMODE(info.st_mode)
        if actual_mode & ~mode:
            raise RuntimeError("created directory has permissions broader than requested")
    except (OSError, RuntimeError) as exc:
        os.close(directory_fd)
        return None, _result("verification_failed", error_number=getattr(exc, "errno", None), message=str(exc))

    metadata = {
        "device": int(info.st_dev),
        "inode": int(info.st_ino),
        "mode": int(stat.S_IMODE(info.st_mode)),
        "uid": int(info.st_uid),
        "gid": int(info.st_gid),
    }
    return directory_fd, _result("created_atomic", metadata=metadata)


def close_directory(directory_fd: int) -> None:
    """Close a descriptor returned by create_directory_at()."""
    os.close(directory_fd)
