#!/usr/bin/env python3
"""Read-only, loopback-only Kubo RPC discovery for BDFS ASCE.

Discovery calls /api/v0/version and /api/v0/id. Optional repository inspection
calls /api/v0/repo/stat and returns only bounded aggregate counters. No content,
pin, config, peer, routing or repository mutation endpoints are exposed.
"""
import ipaddress
import json
import urllib.error
import urllib.parse
import urllib.request

MAX_RESPONSE_BYTES = 64 * 1024
DEFAULT_TIMEOUT = 3.0


class KuboDiscoveryError(ValueError):
    """Raised when a Kubo endpoint is unsafe or discovery fails."""


def validate_endpoint(endpoint):
    parsed = urllib.parse.urlsplit(endpoint)
    if parsed.scheme != "http" or not parsed.hostname:
        raise KuboDiscoveryError("endpoint must be an explicit loopback http URL")
    if parsed.username is not None or parsed.password is not None:
        raise KuboDiscoveryError("credentials in endpoint URLs are forbidden")
    if parsed.query or parsed.fragment or parsed.path not in ("", "/"):
        raise KuboDiscoveryError("endpoint URL must not include path, query or fragment")
    try:
        address = ipaddress.ip_address(parsed.hostname)
    except ValueError as exc:
        raise KuboDiscoveryError("endpoint host must be a loopback IP literal") from exc
    if not address.is_loopback:
        raise KuboDiscoveryError("endpoint must resolve directly to a loopback IP literal")
    try:
        port = parsed.port or 5001
    except ValueError as exc:
        raise KuboDiscoveryError("endpoint port is invalid") from exc
    if not 1 <= port <= 65535:
        raise KuboDiscoveryError("endpoint port is invalid")
    host = f"[{address.compressed}]" if address.version == 6 else address.compressed
    return f"http://{host}:{port}"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _rpc_json(base_url, method, timeout):
    request = urllib.request.Request(
        f"{base_url}/api/v0/{method}",
        data=b"",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    # Do not let ambient HTTP_PROXY/HTTPS_PROXY settings route local RPC off-host.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
    try:
        with opener.open(request, timeout=timeout) as response:
            if response.status != 200:
                raise KuboDiscoveryError(f"Kubo {method} returned HTTP {response.status}")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise KuboDiscoveryError(f"Kubo {method} returned HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise KuboDiscoveryError(f"Kubo {method} request failed: {exc}") from exc
    if len(raw) > MAX_RESPONSE_BYTES:
        raise KuboDiscoveryError(f"Kubo {method} response exceeded size limit")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise KuboDiscoveryError(f"Kubo {method} returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise KuboDiscoveryError(f"Kubo {method} response must be a JSON object")
    return payload


def _validate_timeout(timeout):
    if not 0 < timeout <= 10:
        raise KuboDiscoveryError("timeout must be greater than 0 and at most 10 seconds")


def discover(endpoint, timeout=DEFAULT_TIMEOUT):
    """Return bounded node identity/version metadata; never access user content."""
    _validate_timeout(timeout)
    base_url = validate_endpoint(endpoint)
    version = _rpc_json(base_url, "version", timeout)
    identity = _rpc_json(base_url, "id", timeout)
    version_text = version.get("Version")
    peer_id = identity.get("ID")
    if not isinstance(version_text, str) or not version_text:
        raise KuboDiscoveryError("Kubo version response is missing Version")
    if not isinstance(peer_id, str) or not peer_id:
        raise KuboDiscoveryError("Kubo identity response is missing ID")
    return {
        "adapter": "bdfs.asce.kubo-local",
        "endpoint": base_url,
        "version": version_text,
        "peer_id": peer_id,
        "read_only": True,
        "operations": ["version", "id"],
        "content_accessed": False,
        "pin_state_accessed": False,
        "configuration_accessed": False,
    }


def inspect_repository(endpoint, timeout=DEFAULT_TIMEOUT):
    """Return aggregate repo counters only; never expose the local repo path."""
    _validate_timeout(timeout)
    base_url = validate_endpoint(endpoint)
    stats = _rpc_json(base_url, "repo/stat", timeout)
    counters = {}
    for field in ("RepoSize", "StorageMax", "NumObjects"):
        value = stats.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise KuboDiscoveryError(f"Kubo repo/stat response has invalid {field}")
        counters[field.lower()] = value
    repo_version = stats.get("Version")
    if repo_version is not None and (
        not isinstance(repo_version, str) or len(repo_version) > 128
    ):
        raise KuboDiscoveryError("Kubo repo/stat response has invalid Version")
    result = {
        "adapter": "bdfs.asce.kubo-local",
        "endpoint": base_url,
        "read_only": True,
        "operations": ["repo/stat"],
        "repository_statistics": counters,
        "repository_path_exposed": False,
        "content_accessed": False,
        "pin_state_accessed": False,
        "configuration_accessed": False,
        "peer_data_accessed": False,
    }
    if repo_version:
        result["repository_version"] = repo_version
    return result
