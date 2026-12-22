"""BDFS local vault descriptor validation; metadata-only and offline."""
from __future__ import annotations

import re
from typing import Any

FORBIDDEN = re.compile(
    r"(password|passwd|token|private.?key|secret.?value|credential|"
    r"recovery.?code|mfa|plaintext|decrypted.?payload|bearer|api.?key)",
    re.IGNORECASE,
)
KINDS = {"encrypted_file", "secret_encryption", "kms", "knowledge", "snippet", "audit"}
REQUIRED_FIELDS = {
    "schema_version", "vault_id", "kind", "format_id",
    "storage_class", "source_sha", "enabled",
}
ALLOWED_FIELDS = REQUIRED_FIELDS | {"notes"}
VAULT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]+$")
SHA_RE = re.compile(r"^[0-9a-fA-F]{40,64}$")


class VaultDescriptorError(ValueError):
    """Raised when a local vault descriptor is malformed or unsafe."""


def _reject_sensitive_keys(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if FORBIDDEN.search(str(key)):
                raise VaultDescriptorError(f"sensitive field prohibited: {path}.{key}")
            _reject_sensitive_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for i, child in enumerate(value):
            _reject_sensitive_keys(child, f"{path}[{i}]")


def validate_local_descriptor(descriptor: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(descriptor, dict):
        raise VaultDescriptorError("descriptor must be an object")
    _reject_sensitive_keys(descriptor)
    missing = sorted(REQUIRED_FIELDS - descriptor.keys())
    if missing:
        raise VaultDescriptorError("missing fields: " + ", ".join(missing))
    unknown = sorted(descriptor.keys() - ALLOWED_FIELDS)
    if unknown:
        raise VaultDescriptorError("unsupported fields: " + ", ".join(unknown))
    if descriptor["schema_version"] != "1.0":
        raise VaultDescriptorError("unsupported schema version")
    vault_id = descriptor["vault_id"]
    if (
        not isinstance(vault_id, str)
        or len(vault_id) < 2
        or len(vault_id) > 100
        or not VAULT_ID_RE.fullmatch(vault_id)
    ):
        raise VaultDescriptorError("vault_id must be a valid 2-100 character identifier")
    kind = descriptor["kind"]
    if not isinstance(kind, str) or kind not in KINDS:
        raise VaultDescriptorError("unsupported vault kind")
    for key in ("format_id", "storage_class"):
        value = descriptor[key]
        if not isinstance(value, str) or not value.strip() or len(value) > 100:
            raise VaultDescriptorError(f"{key} must be a non-empty string of at most 100 characters")
    enabled = descriptor["enabled"]
    if not isinstance(enabled, bool) or enabled:
        raise VaultDescriptorError("live activation is prohibited")
    sha = descriptor["source_sha"]
    if sha is not None and (not isinstance(sha, str) or not SHA_RE.fullmatch(sha)):
        raise VaultDescriptorError("source_sha must be a 40-64 character Git object ID or null")
    if "notes" in descriptor and (
        not isinstance(descriptor["notes"], str) or len(descriptor["notes"]) > 2000
    ):
        raise VaultDescriptorError("notes must be a string of at most 2000 characters")
    return descriptor
