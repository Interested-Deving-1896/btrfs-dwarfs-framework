"""Offline inventory checks for quarantined build-output trees.

This is a post-extraction policy check, not a secure archive extractor. The
trusted extraction boundary must reject traversal and links before writing;
this module detects unsafe entries in an already-created quarantine tree.
"""
import os
import stat
from pathlib import Path


class OutputPolicyError(ValueError):
    """Raised when a quarantined output tree violates the artifact policy."""


def validate_output_tree(root, *, max_files=10000, max_total_bytes=2 * 1024**3,
                         max_file_bytes=512 * 1024**2):
    """Return a deterministic inventory or reject links, special files and limits.

    No symlinks, hard-linked files, sockets, devices, FIFOs, or non-regular
    filesystem entries are accepted. The root itself must be a real directory.
    """
    root_path = Path(root)
    try:
        root_stat = root_path.lstat()
    except OSError as exc:
        raise OutputPolicyError("output root is unavailable") from exc
    if stat.S_ISLNK(root_stat.st_mode) or not stat.S_ISDIR(root_stat.st_mode):
        raise OutputPolicyError("output root must be a real directory")

    root_real = root_path.resolve(strict=True)
    inventory = []
    total_bytes = 0
    stack = [root_real]

    while stack:
        directory = stack.pop()
        try:
            entries = sorted(os.scandir(directory), key=lambda entry: entry.name)
        except OSError as exc:
            raise OutputPolicyError("cannot enumerate output directory") from exc

        for entry in entries:
            path = Path(entry.path)
            relative = path.relative_to(root_real).as_posix()
            if not relative or relative.startswith("/") or "\\" in relative:
                raise OutputPolicyError("invalid output path")
            if any(part in ("", ".", "..") for part in relative.split("/")):
                raise OutputPolicyError("unsafe output path")

            try:
                metadata = entry.stat(follow_symlinks=False)
            except OSError as exc:
                raise OutputPolicyError("cannot inspect output entry") from exc

            mode = metadata.st_mode
            if stat.S_ISLNK(mode):
                raise OutputPolicyError("symbolic links are not permitted: " + relative)
            if stat.S_ISDIR(mode):
                stack.append(path)
                continue
            if not stat.S_ISREG(mode):
                raise OutputPolicyError("special files are not permitted: " + relative)
            if metadata.st_nlink != 1:
                raise OutputPolicyError("hard-linked files are not permitted: " + relative)
            if metadata.st_size > max_file_bytes:
                raise OutputPolicyError("file exceeds per-file size limit: " + relative)

            total_bytes += metadata.st_size
            if total_bytes > max_total_bytes:
                raise OutputPolicyError("output tree exceeds total size limit")
            inventory.append({
                "path": relative,
                "size": metadata.st_size,
                "mode": stat.S_IMODE(mode),
            })
            if len(inventory) > max_files:
                raise OutputPolicyError("output tree exceeds file-count limit")

    return {
        "files": sorted(inventory, key=lambda item: item["path"]),
        "file_count": len(inventory),
        "total_bytes": total_bytes,
        "policy": "quarantine-inventory-v1",
        "execution_performed": False,
        "attestation_verified": False,
    }
