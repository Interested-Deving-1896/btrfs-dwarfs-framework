"""Read-only ARRE restore filtering for BDFS fixture tests.

This module deliberately does not call BTRFS, DwarFS, IPFS, or the workspace
supervisor. Tombstones are supplied from an authoritative journal outside the
snapshot being inspected; a restored snapshot can therefore never override a
forget decision in this adapter.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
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


def _validate_tombstone(tombstone: Mapping[str, Any]) -> dict[str, str]:
    if not isinstance(tombstone, Mapping):
        raise RecallAdapterError("malformed tombstone")
    record_id, scope, stamp = tombstone.get("id"), tombstone.get("scope"), tombstone.get("at")
    if not isinstance(record_id, str) or not record_id.strip():
        raise RecallAdapterError("malformed tombstone ID")
    if not isinstance(scope, str) or not scope.strip():
        raise RecallAdapterError("malformed tombstone scope")
    _timestamp(stamp)
    return {"id": record_id, "scope": scope, "at": stamp}


def _load_tombstone_journal_unlocked(journal_path: str | Path, *, snapshot_root: str | Path) -> list[dict[str, str]]:
    """Load a durable JSONL tombstone journal kept outside the snapshot domain."""
    import json

    journal = Path(journal_path).resolve()
    rollback_root = Path(snapshot_root).resolve()
    if journal == rollback_root or rollback_root in journal.parents:
        raise RecallAdapterError("tombstone journal must be outside the snapshot rollback domain")
    if not journal.exists():
        return []
    result: dict[str, dict[str, str]] = {}
    try:
        lines = journal.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise RecallAdapterError("cannot read authoritative tombstone journal") from exc
    for number, line in enumerate(lines, 1):
        try:
            value = json.loads(line)
            tombstone = _validate_tombstone(value)
        except (json.JSONDecodeError, RecallAdapterError):
            raise RecallAdapterError(f"corrupt authoritative tombstone journal at line {number}") from None
        previous = result.get(tombstone["id"])
        if previous is not None and previous["scope"] != tombstone["scope"]:
            raise RecallAdapterError("conflicting tombstone scope in authoritative journal")
        result[tombstone["id"]] = tombstone
    return [result[key] for key in sorted(result)]


def load_tombstone_journal(journal_path: str | Path, *, snapshot_root: str | Path) -> list[dict[str, str]]:
    """Read a consistent journal snapshot under a shared POSIX sidecar lock."""
    import fcntl

    journal = Path(journal_path).resolve()
    rollback_root = Path(snapshot_root).resolve()
    if journal == rollback_root or rollback_root in journal.parents:
        raise RecallAdapterError("tombstone journal must be outside the snapshot rollback domain")
    if not journal.exists():
        return []
    lock_path = journal.with_name(journal.name + ".lock")
    try:
        with lock_path.open("a", encoding="utf-8") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_SH)
            return _load_tombstone_journal_unlocked(journal, snapshot_root=rollback_root)
    except OSError as exc:
        raise RecallAdapterError("cannot read authoritative tombstone journal") from exc


def append_tombstone_journal(
    journal_path: str | Path,
    tombstone: Mapping[str, Any],
    *,
    snapshot_root: str | Path,
) -> dict[str, str]:
    """Durably append one tombstone outside the rollback domain (Linux/POSIX)."""
    import fcntl
    import json
    import os

    value = _validate_tombstone(tombstone)
    journal = Path(journal_path).resolve()
    rollback_root = Path(snapshot_root).resolve()
    if journal == rollback_root or rollback_root in journal.parents:
        raise RecallAdapterError("tombstone journal must be outside the snapshot rollback domain")
    journal.parent.mkdir(parents=True, exist_ok=True)
    lock_path = journal.with_name(journal.name + ".lock")
    try:
        with lock_path.open("a", encoding="utf-8") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            existing = _load_tombstone_journal_unlocked(journal, snapshot_root=rollback_root)
            by_id = {item["id"]: item for item in existing}
            previous = by_id.get(value["id"])
            if previous is not None:
                if previous["scope"] != value["scope"]:
                    raise RecallAdapterError("conflicting tombstone scope for record ID")
                return previous
            descriptor = os.open(journal, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            try:
                payload = (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
                remaining = memoryview(payload)
                while remaining:
                    written = os.write(descriptor, remaining)
                    if written <= 0:
                        raise OSError("short write while appending tombstone")
                    remaining = remaining[written:]
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
            directory = os.open(journal.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
            return value
    except OSError as exc:
        raise RecallAdapterError("cannot durably append authoritative tombstone") from exc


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

def restored_view_from_journal(
    snapshot_records: Iterable[Mapping[str, Any]],
    journal_path: str | Path,
    *,
    snapshot_root: str | Path,
    authorized_scope: str,
) -> list[dict[str, Any]]:
    """Load the authoritative journal and filter a snapshot before exposure."""
    tombstones = load_tombstone_journal(journal_path, snapshot_root=snapshot_root)
    return restored_view(
        snapshot_records,
        tombstones,
        authorized_scope=authorized_scope,
    )
\n