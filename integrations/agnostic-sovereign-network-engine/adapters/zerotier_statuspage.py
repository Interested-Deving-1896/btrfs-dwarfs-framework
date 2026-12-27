"""Read-only public Statuspage collector for ZeroTier; no Central API access."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

STATUS_URL = "https://status.zerotier.com/api/v2/summary.json"
ALLOWED_HOST = "status.zerotier.com"
TIMEOUT_SECONDS = 5
MAX_RESPONSE_BYTES = 1_048_576
USER_AGENT = "BDFS-ASNE/0.1 (read-only-statuspage)"
VALID_INDICATORS = {"none", "minor", "major", "critical"}
VALID_COMPONENT_STATES = {
    "operational", "degraded_performance", "partial_outage",
    "major_outage", "under_maintenance",
}


class ZeroTierStatusError(RuntimeError):
    """Raised when public status evidence is unavailable or malformed."""


class _SameHostRedirectHandler(HTTPRedirectHandler):
    """Reject cross-origin redirects before urllib sends the redirected request."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        try:
            valid_port = target.port in (None, 443)
        except ValueError:
            valid_port = False
        if (target.scheme.lower() != "https" or target.hostname != ALLOWED_HOST
                or not valid_port or target.username or target.password):
            raise ZeroTierStatusError("Statuspage redirect outside the approved origin rejected")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _safe_urlopen(request, *, timeout):
    return build_opener(_SameHostRedirectHandler()).open(request, timeout=timeout)


def _validate_payload(payload: object) -> dict:
    if not isinstance(payload, dict):
        raise ZeroTierStatusError("Statuspage response must be a JSON object")
    page = payload.get("page")
    status = payload.get("status")
    components = payload.get("components")
    incidents = payload.get("incidents")
    if not isinstance(page, dict) or not isinstance(page.get("id"), str):
        raise ZeroTierStatusError("Statuspage page metadata is missing")
    if not isinstance(page.get("name"), str):
        raise ZeroTierStatusError("Statuspage page name is missing")
    if not isinstance(status, dict) or status.get("indicator") not in VALID_INDICATORS:
        raise ZeroTierStatusError("Statuspage overall status is invalid")
    if not isinstance(status.get("description"), str):
        raise ZeroTierStatusError("Statuspage status description is missing")
    if not isinstance(components, list) or not isinstance(incidents, list):
        raise ZeroTierStatusError("Statuspage components/incidents must be arrays")

    safe_components = []
    for item in components:
        if not isinstance(item, dict):
            raise ZeroTierStatusError("Statuspage component record is invalid")
        if not all(isinstance(item.get(k), str) for k in ("id", "name", "status")):
            raise ZeroTierStatusError("Statuspage component fields are invalid")
        if item["status"] not in VALID_COMPONENT_STATES:
            raise ZeroTierStatusError("Statuspage component state is unknown")
        safe_components.append({
            "id": item["id"], "name": item["name"], "status": item["status"]
        })

    safe_incidents = []
    for item in incidents:
        if not isinstance(item, dict):
            raise ZeroTierStatusError("Statuspage incident record is invalid")
        if not all(isinstance(item.get(k), str) for k in ("id", "name", "status", "impact")):
            raise ZeroTierStatusError("Statuspage incident fields are invalid")
        safe_incidents.append({
            "id": item["id"], "name": item["name"],
            "status": item["status"], "impact": item["impact"],
            "shortlink": item.get("shortlink") if isinstance(item.get("shortlink"), str) else None,
        })

    return {
        "page": {"id": page["id"], "name": page["name"],
                 "updated_at": page.get("updated_at") if isinstance(page.get("updated_at"), str) else None},
        "status": {"indicator": status["indicator"], "description": status["description"]},
        "components": safe_components,
        "incidents": safe_incidents,
    }


def inspect_public_status(*, opener: Callable = urlopen, retrieved_at: str | None = None) -> dict:
    """Fetch one bounded public snapshot; never authenticates or mutates."""
    request = Request(
        STATUS_URL,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    try:
        with (opener or _safe_urlopen)(request, timeout=TIMEOUT_SECONDS) as response:
            final_url = urlsplit(response.geturl())
            if (final_url.scheme.lower() != "https" or final_url.hostname != ALLOWED_HOST
                    or final_url.port not in (None, 443) or final_url.username or final_url.password):
                raise ZeroTierStatusError("Statuspage redirected outside the approved host")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except ZeroTierStatusError:
        raise
    except (HTTPError, URLError, TimeoutError, OSError):
        raise ZeroTierStatusError("ZeroTier public Statuspage request failed") from None

    if len(raw) > MAX_RESPONSE_BYTES:
        raise ZeroTierStatusError("Statuspage response exceeds the configured size limit")
    try:
        decoded = raw.decode("utf-8")
        payload = json.loads(decoded)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ZeroTierStatusError("Statuspage response is not valid UTF-8 JSON") from None

    normalized = _validate_payload(payload)
    return {
        "provider": "zerotier",
        "source_url": STATUS_URL,
        "evidence_class": "vendor_public_status_snapshot",
        "retrieved_at": retrieved_at or datetime.now(timezone.utc).isoformat(),
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "parser_version": "1.0.0",
        "mode": "read-only",
        **normalized,
        "limitations": [
            "Public service status is not proof of a specific customer account's security.",
            "A green service indicator does not establish control-plane integrity or data-plane reachability.",
            "No ZeroTier Central account, network, member, token, route, DNS or local node data is queried.",
        ],
    }
