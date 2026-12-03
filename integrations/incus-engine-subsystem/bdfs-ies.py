#!/usr/bin/env python3
"""Optional BDFS client for the IES Runtime Contract v1 local provider.

Only read-only instances.inspect is exposed. Provider and Incus API readback
must agree before output is trusted. No shell commands or mutations are used.
"""
import argparse
import hashlib
import http.client
import json
import re
import socket
import sys
import uuid
from datetime import datetime, timezone
from urllib.parse import quote, urlencode


CONTRACT = "1.0.0"
INSPECT_SCOPE = "ies.instances.inspect"
DIGEST_RE = re.compile(r"^sha256:[a-f0-9]{64}$")
SAFE_FIELDS = ("name", "status", "status_code", "type", "architecture", "created_at", "last_used_at")


class ConsumerError(Exception):
    pass


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, socket_path, timeout=10):
        super().__init__("localhost", timeout=timeout)
        self.socket_path = socket_path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.socket_path)


def canonical_digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(data).hexdigest()


def parse_time(value):
    if not isinstance(value, str):
        raise ConsumerError("provider timestamp is missing")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ConsumerError("provider timestamp is invalid") from exc
    if parsed.tzinfo is None:
        raise ConsumerError("provider timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def validate_descriptor(descriptor, socket_path):
    if not isinstance(descriptor, dict) or descriptor.get("contract_version") != CONTRACT:
        raise ConsumerError("IES contract version is missing or incompatible")
    if descriptor.get("provider_id") != "incus-local" or descriptor.get("service_state") != "ready":
        raise ConsumerError("IES provider identity or service state is not acceptable")
    if descriptor.get("capabilities_path") != "/v1/capabilities":
        raise ConsumerError("IES capabilities endpoint is not the v1 endpoint")
    transports = descriptor.get("transports")
    if not isinstance(transports, list) or not any(
        isinstance(item, dict)
        and item.get("kind") == "unix-domain-socket-json"
        and item.get("endpoint") == socket_path
        and item.get("peer_credentials_required") is True
        for item in transports
    ):
        raise ConsumerError("IES does not advertise the configured peer-authenticated local socket")
    now = datetime.now(timezone.utc)
    if parse_time(descriptor.get("expires_at")) <= now:
        raise ConsumerError("IES runtime descriptor has expired")


def validate_capabilities(capabilities):
    if not isinstance(capabilities, dict) or capabilities.get("contract_version") != CONTRACT:
        raise ConsumerError("IES capability contract version is incompatible")
    if capabilities.get("provider_id") != "incus-local":
        raise ConsumerError("IES capability provider identity does not match the descriptor")
    now = datetime.now(timezone.utc)
    issued = parse_time(capabilities.get("issued_at"))
    expires = parse_time(capabilities.get("expires_at"))
    if issued > now or expires <= now or expires <= issued:
        raise ConsumerError("IES capability evidence is stale or has an invalid validity window")
    entries = capabilities.get("capabilities")
    if not isinstance(entries, list):
        raise ConsumerError("IES capabilities list is malformed")
    matches = [entry for entry in entries if isinstance(entry, dict)
               and entry.get("operation_id") == "instances.inspect"]
    if len(matches) != 1:
        raise ConsumerError("IES must advertise exactly one instances.inspect capability")
    item = matches[0]
    if item.get("state") != "supported" or item.get("scope") != INSPECT_SCOPE:
        raise ConsumerError("IES instances.inspect is not explicitly supported")
    return item


def safe_metadata(metadata):
    if not isinstance(metadata, dict):
        raise ConsumerError("Incus readback metadata is malformed")
    return {key: metadata[key] for key in SAFE_FIELDS if key in metadata}


def request_json(socket_path, method, path, payload=None, timeout=10):
    connection = UnixHTTPConnection(socket_path, timeout)
    body = None if payload is None else json.dumps(payload, separators=(",", ":")).encode()
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
        headers["Content-Length"] = str(len(body))
    try:
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        raw = response.read(1024 * 1024)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ConsumerError("IES returned a malformed JSON response") from exc
        if response.status < 200 or response.status >= 300:
            code = data.get("error", {}).get("code", "PROVIDER_ERROR") if isinstance(data, dict) else "PROVIDER_ERROR"
            raise ConsumerError(f"IES request failed: {code}")
        return data
    except (OSError, http.client.HTTPException) as exc:
        raise ConsumerError("IES local runtime socket is unavailable") from exc
    finally:
        connection.close()


def incus_readback(socket_path, project, instance, timeout=10):
    path = f"/1.0/instances/{quote(instance, safe='')}?" + urlencode({"project": project})
    connection = UnixHTTPConnection(socket_path, timeout)
    try:
        connection.request("GET", path, headers={"Accept": "application/json"})
        response = connection.getresponse()
        raw = response.read(1024 * 1024)
        if response.status < 200 or response.status >= 300:
            raise ConsumerError("independent Incus API readback failed")
        envelope = json.loads(raw.decode("utf-8"))
        if envelope.get("type") != "sync" or envelope.get("status") != "Success":
            raise ConsumerError("independent Incus API readback was not successful")
        return envelope.get("metadata")
    except (OSError, http.client.HTTPException, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ConsumerError("independent Incus API readback is unavailable") from exc
    finally:
        connection.close()


def discover(socket_path):
    descriptor = request_json(socket_path, "GET", "/.well-known/ies-runtime")
    validate_descriptor(descriptor, socket_path)
    capabilities = request_json(socket_path, "GET", "/v1/capabilities")
    validate_capabilities(capabilities)
    return descriptor, capabilities


def inspect(socket_path, incus_socket, project, instance, timeout_ms):
    _descriptor, _capabilities = discover(socket_path)
    request_id = str(uuid.uuid4())
    request = {
        "contract_version": CONTRACT,
        "request_id": request_id,
        "operation_id": "instances.inspect",
        "target": {"project": project, "instance": instance},
        "parameters": {},
        "timeout_ms": timeout_ms,
        "idempotency_key": "bdfs-ies-" + uuid.uuid4().hex
    }
    result = request_json(socket_path, "POST", "/v1/operations", request,
                          timeout=max(1, timeout_ms / 1000))
    if result.get("contract_version") != CONTRACT or result.get("request_id") != request_id:
        raise ConsumerError("IES operation response does not match the submitted request")
    if result.get("operation_id") != "instances.inspect" or result.get("state") != "succeeded":
        raise ConsumerError("IES did not complete the requested inspection")
    evidence = result.get("evidence")
    if not isinstance(evidence, dict) or evidence.get("provider_id") != "incus-local":
        raise ConsumerError("IES operation evidence is missing or untrusted")
    if evidence.get("request_id") != request_id or evidence.get("operation_id") != "instances.inspect":
        raise ConsumerError("IES operation evidence does not bind to the request")
    if evidence.get("resource") != {"kind": "instance", "reference": f"{project}/{instance}"}:
        raise ConsumerError("IES evidence resource does not match the requested instance")
    digest = evidence.get("result_digest")
    if not isinstance(digest, str) or not DIGEST_RE.fullmatch(digest):
        raise ConsumerError("IES evidence digest is malformed")
    verification = evidence.get("verification")
    if not isinstance(verification, dict) or verification.get("method") != "incus-api-readback":
        raise ConsumerError("IES did not report Incus API readback")
    parse_time(evidence.get("observed_at"))
    parse_time(verification.get("verified_at"))

    # Independently query Incus from the consumer side and compare the complete
    # metadata digest and the safe result projection before accepting the result.
    metadata = incus_readback(incus_socket, project, instance, timeout_ms / 1000)
    if canonical_digest(metadata) != digest:
        raise ConsumerError("IES evidence does not match independent Incus readback")
    if result.get("result") != safe_metadata(metadata):
        raise ConsumerError("IES result does not match independent Incus readback")
    return result


def main():
    parser = argparse.ArgumentParser(description="Fail-closed, read-only IES consumer for BDFS")
    parser.add_argument("--socket", default="/run/ies/runtime.sock", help="IES Unix socket")
    parser.add_argument("--incus-socket", default="/var/lib/incus/unix.socket",
                        help="Incus Unix socket used for independent readback")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("discover", help="validate IES v1 descriptor and inspect capability")
    show = sub.add_parser("inspect", help="inspect one instance through IES and verify with Incus readback")
    show.add_argument("--project", default="default")
    show.add_argument("--instance", required=True)
    show.add_argument("--timeout-ms", type=int, default=10000)
    args = parser.parse_args()
    try:
        if args.command == "discover":
            descriptor, capabilities = discover(args.socket)
            output = {"descriptor": descriptor, "capabilities": capabilities}
        else:
            if not 100 <= args.timeout_ms <= 300000:
                raise ConsumerError("timeout-ms must be between 100 and 300000")
            output = inspect(args.socket, args.incus_socket, args.project, args.instance, args.timeout_ms)
        print(json.dumps(output, indent=2, sort_keys=True))
    except ConsumerError as exc:
        print(f"bdfs-ies: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
