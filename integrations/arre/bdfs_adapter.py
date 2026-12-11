"""Read-only ARRE restore filtering for BDFS fixture tests.

This module deliberately does not call BTRFS, DwarFS, IPFS, or the workspace
supervisor. Tombstones are supplied from an authoritative journal outside the
snapshot being inspected; a restored snapshot can therefore never override a
forget decision in this adapter.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, Mapping, Any


class RecallAdapterError(ValueError):
    """Raised when fixture data is incomplete, malformed, or out of scope."""


def _timestamp(value: Any) -> datetime:
    if not isinstance(value, str):
        raise RecallAdapterError("timestamp must be timezone-aware ISO-8601")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise RecallAdapterError("timestamp must be timezone-aware ISO-8601") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise RecallAdapterError("timestamp must be timezone-aware ISO-8601")
    return parsed.astimezone(timezone.utc)


def restored_view(
    snapshot_records: Iterable[Mapping[str, Any]],
    authoritative_tombstones: Iterable[Mapping[str, Any]],
    *,
    authorized_scope: str,
) -> list[dict[str, Any]]:
    """Return records safe to expose after restore; never modifies either input."""
    if not isinstance(authorized_scope, str) or not authorized_scope.strip():
        raise RecallAdapterError("an exact authorized scope is required")

    forgotten: set[str] = set()
    for tombstone in authoritative_tombstones:
        if not isinstance(tombstone, Mapping):
            raise RecallAdapterError("malformed tombstone")
        record_id, scope = tombstone.get("id"), tombstone.get("scope")
        if not isinstance(record_id, str) or not record_id.strip():
            raise RecallAdapterError("malformed tombstone ID")
        if not isinstance(scope, str) or not scope.strip():
            raise RecallAdapterError("malformed tombstone scope")
        _timestamp(tombstone.get("at"))
        if scope == authorized_scope:
            forgotten.add(record_id)

    visible: dict[str, dict[str, Any]] = {}
    for source in snapshot_records:
        if not isinstance(source, Mapping):
            raise RecallAdapterError("malformed snapshot record")
        record = dict(source)
        record_id = record.get("id")
        scope = record.get("scope")
        if not isinstance(record_id, str) or not record_id.strip():
            raise RecallAdapterError("snapshot record has invalid ID")
        if not isinstance(scope, str) or not scope.strip():
            raise RecallAdapterError("snapshot record has invalid scope")
        if scope != authorized_scope:
            continue
        if "schema_version" in record:
            owner = record.get("owner")
            dimensions = record.get("scope_dimensions")
            retention = record.get("retention")
            if record.get("schema_version") != "arre.record.v1" or isinstance(record.get("revision"), bool) or not isinstance(record.get("revision"), int) or record["revision"] < 1:
                raise RecallAdapterError("unsupported or invalid versioned record identity")
            if not isinstance(owner, Mapping) or not isinstance(owner.get("principal"), str) or not owner["principal"].strip():
                raise RecallAdapterError("versioned record owner is invalid")
            if not isinstance(dimensions, Mapping) or not dimensions or not all(isinstance(v, str) and v.strip() for v in dimensions.values()):
                raise RecallAdapterError("versioned record scope dimensions are invalid")
            if not isinstance(retention, Mapping) or retention.get("policy") not in {"explicit", "ephemeral"} or not isinstance(retention.get("consent_recorded_at"), str):
                raise RecallAdapterError("versioned record retention metadata is invalid")
            if record.get("lifecycle") not in {"active", "expired", "forgotten"}:
                raise RecallAdapterError("versioned record lifecycle is invalid")
            if record["lifecycle"] != "active":
                continue
        if record_id in forgotten:
            continue
        if record_id in visible and visible[record_id] != record:
            raise RecallAdapterError("conflicting duplicate record ID")
        visible[record_id] = record
    return [visible[key] for key in sorted(visible)]

