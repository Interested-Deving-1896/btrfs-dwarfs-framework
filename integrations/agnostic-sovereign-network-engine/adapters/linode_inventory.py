"""Read-only Linode inventory adapter for ASNE.

This module deliberately exposes no write methods. It uses only the Python
standard library and accepts an injectable opener for deterministic tests.
"""
from __future__ import annotations

import json
import os
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API_ROOT = "https://api.linode.com/v4"
MAX_PAGES = 5
PAGE_SIZE = 100
TIMEOUT_SECONDS = 10
SAFE_INSTANCE_FIELDS = ("id", "label", "region", "type", "status", "created", "updated")


class LinodeInventoryError(RuntimeError):
    """Raised when a bounded, read-only Linode inventory request fails."""


def _normalize_instance(item: dict) -> dict:
    if not isinstance(item, dict) or not isinstance(item.get("id"), int):
        raise LinodeInventoryError("Linode API returned an invalid instance record")
    return {key: item[key] for key in SAFE_INSTANCE_FIELDS if key in item}


def inspect_instances(
    token: str | None = None,
    *,
    opener: Callable = urlopen,
    api_root: str = API_ROOT,
) -> dict:
    """Return sanitized Linode instance inventory; never performs mutations."""
    credential = token or os.environ.get("LINODE_API_TOKEN")
    if not credential or not credential.strip():
        raise LinodeInventoryError("LINODE_API_TOKEN is required")
    if api_root != API_ROOT:
        raise LinodeInventoryError("Only the official Linode API endpoint is allowed")

    instances = []
    pages_seen = 0
    for page in range(1, MAX_PAGES + 1):
        query = urlencode({"page": page, "page_size": PAGE_SIZE})
        request = Request(
            f"{API_ROOT}/linode/instances?{query}",
            headers={
                "Authorization": f"Bearer {credential}",
                "Accept": "application/json",
                "User-Agent": "BDFS-ASNE/0.1 read-only-inventory",
            },
            method="GET",
        )
        try:
            with opener(request, timeout=TIMEOUT_SECONDS) as response:
                payload = json.loads(response.read(2_000_001).decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
            # Do not include exception text: HTTP/client errors may echo secrets.
            raise LinodeInventoryError("Linode inventory request failed") from None

        data = payload.get("data") if isinstance(payload, dict) else None
        pages = payload.get("pages") if isinstance(payload, dict) else None
        if not isinstance(data, list) or not isinstance(pages, int) or pages < 1:
            raise LinodeInventoryError("Linode API returned an invalid pagination envelope")
        instances.extend(_normalize_instance(item) for item in data)
        pages_seen = page
        if page >= pages:
            break
    else:
        raise LinodeInventoryError("Linode inventory exceeds the configured page bound")

    return {
        "provider": "linode",
        "operation": "inspect",
        "mode": "read-only",
        "pages_read": pages_seen,
        "instance_count": len(instances),
        "instances": instances,
    }
