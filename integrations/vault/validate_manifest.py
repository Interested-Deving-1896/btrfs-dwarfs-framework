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


class VaultDescriptorError(ValueError):
    pass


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
    required = {"schema_version", "vault_id", "kind", "format_id", "storage_class", "source_sha", "enabled"}
    missing = sorted(required - descriptor.keys())
    if missing:
        raise VaultDescriptorError("missing fields: " + ", ".join(missing))
    if descriptor["schema_version"] != "1.0":
        raise VaultDescriptorError("unsupported schema version")
    if descriptor["kind"] not in KINDS:
        raise VaultDescriptorError("unsupported vault kind")
    if not isinstance(descriptor["enabled"], bool) or descriptor["enabled"]:
        raise VaultDescriptorError("live activation is prohibited")
    sha = descriptor["source_sha"]
    if sha is not None and not re.fullmatch(r"[0-9a-fA-F]{40,64}", str(sha)):
        raise VaultDescriptorError("source_sha must be a Git object ID or null")
    for key in ("vault_id", "format_id", "storage_class"):
        if not isinstance(descriptor[key], str) or not descriptor[key].strip():
            raise VaultDescriptorError(f"{key} must be a non-empty string")
    return descriptor
