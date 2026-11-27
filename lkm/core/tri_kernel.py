"""Fail-closed tri-kernel profile validation and retention policy.

The profile is deliberately opt-in. A draft profile is descriptive only; an
active profile must pin immutable source commits and package SHA-256 digests.
This module never installs packages or edits bootloader state.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

DEFAULT_PROFILE = Path("/etc/bdfs/tri-kernel-profile.json")
ROLE_ORDER = ("primary", "fallback_1", "fallback_2")
EXPECTED_PROVIDERS = {
    "primary": "liqxanmod",
    "fallback_1": "liquorix",
    "fallback_2": "xanmod",
}
EXPECTED_REPOSITORIES = {
    "primary": "https://github.com/Interested-Deving-1896/liqxanmod",
    "fallback_1": "https://github.com/Interested-Deving-1896/liquorix-unified-kernel",
    "fallback_2": "https://github.com/Interested-Deving-1896/xanmod-unified-kernel",
}
_SHA1 = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class TriKernelProfileError(ValueError):
    """Raised when a profile is malformed or unsafe to use."""


def profile_path() -> Path:
    return Path(os.environ.get("BDFS_TRI_KERNEL_PROFILE", str(DEFAULT_PROFILE)))


def validate_profile(profile: dict[str, Any]) -> dict[str, Any]:
    """Validate role order and require immutable artifacts before activation."""
    if profile.get("schema_version") != 1:
        raise TriKernelProfileError("Unsupported tri-kernel schema_version.")
    status = profile.get("status")
    if status not in {"draft", "active"}:
        raise TriKernelProfileError("Profile status must be 'draft' or 'active'.")

    roles = profile.get("roles")
    if not isinstance(roles, list) or len(roles) != 3:
        raise TriKernelProfileError("Exactly three ordered kernel roles are required.")

    for role, item in zip(ROLE_ORDER, roles, strict=True):
        if not isinstance(item, dict) or item.get("role") != role:
            raise TriKernelProfileError(f"Kernel roles must be ordered: {ROLE_ORDER}.")
        if item.get("provider_id") != EXPECTED_PROVIDERS[role]:
            raise TriKernelProfileError(
                f"{role} must use provider_id={EXPECTED_PROVIDERS[role]!r}."
            )
        if item.get("source_repo") != EXPECTED_REPOSITORIES[role]:
            raise TriKernelProfileError(
                f"{role} must use canonical source_repo={EXPECTED_REPOSITORIES[role]!r}."
            )

        commit = item.get("source_commit")
        digest = item.get("artifact_sha256")
        packages = item.get("package_names")
        if status == "active":
            if not isinstance(commit, str) or not _SHA1.fullmatch(commit):
                raise TriKernelProfileError(f"{role} requires a full immutable 40-character source_commit.")
            if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
                raise TriKernelProfileError(f"{role} requires a verified artifact_sha256.")
            if not isinstance(packages, list) or not packages or not all(
                isinstance(name, str) and name.strip() for name in packages
            ):
                raise TriKernelProfileError(f"{role} requires explicit package_names.")
        elif commit is not None and (not isinstance(commit, str) or not _SHA1.fullmatch(commit)):
            raise TriKernelProfileError(f"{role} source_commit must be null or a full commit SHA.")
        elif digest is not None and (not isinstance(digest, str) or not _SHA256.fullmatch(digest)):
            raise TriKernelProfileError(f"{role} artifact_sha256 must be null or a SHA-256 digest.")

    return profile


def load_profile(path: Path | None = None) -> dict[str, Any] | None:
    """Load configured profile; missing means disabled, malformed means unsafe."""
    target = path or profile_path()
    try:
        raw = target.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise TriKernelProfileError(f"Cannot read tri-kernel profile {target}: {exc}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise TriKernelProfileError(f"Cannot parse tri-kernel profile {target}: {exc}") from exc
    if not isinstance(data, dict):
        raise TriKernelProfileError("Tri-kernel profile root must be a JSON object.")
    return validate_profile(data)


def protected_provider_ids(path: Path | None = None) -> frozenset[str]:
    """Return providers protected from LKM removal when the profile is active."""
    profile = load_profile(path)
    if profile is None or profile["status"] != "active":
        return frozenset()
    return frozenset(item["provider_id"] for item in profile["roles"])
