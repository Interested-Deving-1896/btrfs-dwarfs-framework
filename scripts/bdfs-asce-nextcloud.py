#!/usr/bin/env python3
"""Unauthenticated, read-only Nextcloud server discovery via status.php.

This prototype performs one bounded HTTPS GET. It does not authenticate,
enumerate users/files/apps, or read or mutate user content.
"""
import ipaddress
import json
import re
import urllib.error
import urllib.parse
import urllib.request

MAX_RESPONSE_BYTES = 64 * 1024
DEFAULT_TIMEOUT = 3.0


class NextcloudDiscoveryError(ValueError):
    """Raised when a Nextcloud endpoint is unsafe or discovery fails."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_endpoint(endpoint):
    parsed = urllib.parse.urlsplit(endpoint)
    if parsed.scheme != "https" or not parsed.hostname:
        raise NextcloudDiscoveryError("endpoint must be an explicit HTTPS URL")
    if parsed.username is not None or parsed.password is not None:
        raise NextcloudDiscoveryError("credentials in endpoint URLs are forbidden")
    if parsed.query or parsed.fragment:
        raise NextcloudDiscoveryError("endpoint URL must not include query or fragment")
    if any(ord(char) < 32 or ord(char) == 127 for char in endpoint) or "\\" in endpoint:
        raise NextcloudDiscoveryError("endpoint URL must not contain control characters or backslashes")
    if "%" in parsed.netloc:
        raise NextcloudDiscoveryError("percent-encoding is forbidden in the endpoint authority")
    hostname = parsed.hostname
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        try:
            ascii_host = hostname.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise NextcloudDiscoveryError("endpoint hostname is invalid") from exc
        labels = ascii_host.rstrip(".").split(".")
        label_pattern = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.IGNORECASE)
        if (
            len(ascii_host) > 253
            or not labels
            or any(not label or len(label) > 63 or not label_pattern.fullmatch(label) for label in labels)
        ):
            raise NextcloudDiscoveryError("endpoint hostname is invalid")
    path = parsed.path
    if re.search(r"%(?![0-9a-fA-F]{2})", path):
        raise NextcloudDiscoveryError("endpoint path contains malformed percent-encoding")
    if re.search(r"%(?:2e|2f|5c|25)", path, re.IGNORECASE):
        raise NextcloudDiscoveryError("endpoint path contains encoded traversal or separator characters")
    if re.search(r"%(?:0[0-9a-f]|1[0-9a-f]|7f)", path, re.IGNORECASE):
        raise NextcloudDiscoveryError("endpoint path contains encoded control characters")
    if any(part in (".", "..") for part in path.split("/")):
        raise NextcloudDiscoveryError("endpoint path must not contain dot segments")
    try:
        port = parsed.port
    except ValueError as exc:
        raise NextcloudDiscoveryError("endpoint port is invalid") from exc
    if port is not None and not 1 <= port <= 65535:
        raise NextcloudDiscoveryError("endpoint port is invalid")
    if parsed.netloc.endswith(":"):
        raise NextcloudDiscoveryError("endpoint port is invalid")
    path = path.rstrip("/")
    return urllib.parse.urlunsplit(("https", parsed.netloc, path, "", ""))


def discover(endpoint, timeout=DEFAULT_TIMEOUT):
    """Return public server status/version metadata without authentication."""
    if not 0 < timeout <= 10:
        raise NextcloudDiscoveryError("timeout must be greater than 0 and at most 10 seconds")
    base_url = validate_endpoint(endpoint)
    request = urllib.request.Request(
        f"{base_url}/status.php",
        headers={"Accept": "application/json", "User-Agent": "BDFS-ASCE-Nextcloud-Discovery/1"},
        method="GET",
    )
    # Do not route an explicitly configured provider endpoint through ambient proxy variables.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
    try:
        with opener.open(request, timeout=timeout) as response:
            if response.status != 200:
                raise NextcloudDiscoveryError(f"Nextcloud status returned HTTP {response.status}")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise NextcloudDiscoveryError(f"Nextcloud status returned HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise NextcloudDiscoveryError(f"Nextcloud status request failed: {exc}") from exc
    if len(raw) > MAX_RESPONSE_BYTES:
        raise NextcloudDiscoveryError("Nextcloud status response exceeded size limit")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise NextcloudDiscoveryError("Nextcloud status returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise NextcloudDiscoveryError("Nextcloud status response must be a JSON object")
    if payload.get("installed") is not True:
        raise NextcloudDiscoveryError("Nextcloud server is not installed or status is indeterminate")
    version = payload.get("version")
    if not isinstance(version, str) or not version:
        raise NextcloudDiscoveryError("Nextcloud status response is missing version")
    return {
        "adapter": "bdfs.asce.nextcloud-discovery",
        "endpoint": base_url,
        "product": payload.get("productname", "Nextcloud"),
        "version": version,
        "installed": True,
        "authenticated": False,
        "read_only": True,
        "operations": ["GET /status.php"],
        "user_content_accessed": False,
    }
