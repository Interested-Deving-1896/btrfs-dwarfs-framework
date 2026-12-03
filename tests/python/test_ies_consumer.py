"""Fail-closed validation tests for the optional BDFS IES client."""
import importlib.util
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "integrations" / "incus-engine-subsystem" / "bdfs-ies.py"
SPEC = importlib.util.spec_from_file_location("bdfs_ies", SCRIPT)
IES = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = IES
SPEC.loader.exec_module(IES)


def stamp(delta):
    return (datetime.now(timezone.utc) + delta).isoformat().replace("+00:00", "Z")


class IESConsumerTests(unittest.TestCase):
    def descriptor(self):
        return {
            "contract_version": "1.0.0",
            "provider_id": "incus-local",
            "provider_version": "0.1.0",
            "service_state": "ready",
            "capabilities_path": "/v1/capabilities",
            "transports": [{
                "kind": "unix-domain-socket-json",
                "endpoint": "/run/ies/runtime.sock",
                "peer_credentials_required": True
            }],
            "issued_at": stamp(timedelta(seconds=-1)),
            "expires_at": stamp(timedelta(minutes=2))
        }

    def capabilities(self, state="supported"):
        return {
            "contract_version": "1.0.0",
            "provider_id": "incus-local",
            "issued_at": stamp(timedelta(seconds=-1)),
            "expires_at": stamp(timedelta(minutes=1)),
            "capabilities": [{
                "operation_id": "instances.inspect",
                "state": state,
                "scope": "ies.instances.inspect"
            }]
        }

    def test_accepts_exact_version_and_peer_authenticated_local_transport(self):
        IES.validate_descriptor(self.descriptor(), "/run/ies/runtime.sock")
        IES.validate_capabilities(self.capabilities())

    def test_rejects_contract_version_mismatch(self):
        descriptor = self.descriptor()
        descriptor["contract_version"] = "2.0.0"
        with self.assertRaises(IES.ConsumerError):
            IES.validate_descriptor(descriptor, "/run/ies/runtime.sock")

    def test_rejects_wrong_or_unprotected_transport(self):
        descriptor = self.descriptor()
        descriptor["transports"][0]["peer_credentials_required"] = False
        with self.assertRaises(IES.ConsumerError):
            IES.validate_descriptor(descriptor, "/run/ies/runtime.sock")

    def test_rejects_expired_descriptor(self):
        descriptor = self.descriptor()
        descriptor["expires_at"] = stamp(timedelta(seconds=-1))
        with self.assertRaises(IES.ConsumerError):
            IES.validate_descriptor(descriptor, "/run/ies/runtime.sock")

    def test_rejects_unknown_or_unsupported_capability_state(self):
        for state in ("unknown", "unsupported", "unavailable", "degraded"):
            with self.subTest(state=state), self.assertRaises(IES.ConsumerError):
                IES.validate_capabilities(self.capabilities(state))

    def test_rejects_stale_capability_evidence(self):
        capabilities = self.capabilities()
        capabilities["expires_at"] = stamp(timedelta(seconds=-1))
        with self.assertRaises(IES.ConsumerError):
            IES.validate_capabilities(capabilities)

    def test_safe_metadata_projection_does_not_expose_incus_config(self):
        metadata = {
            "name": "guest", "status": "Running", "status_code": 103,
            "config": {"user.password": "secret"},
            "volatile.eth0.host_name": "veth-secret"
        }
        self.assertEqual(IES.safe_metadata(metadata), {
            "name": "guest", "status": "Running", "status_code": 103
        })


    def test_inspect_requires_provider_and_independent_incus_readback_to_match(self):
        import uuid
        from unittest.mock import patch

        metadata = {
            "name": "guest", "status": "Running", "status_code": 103,
            "type": "container", "architecture": "x86_64",
            "config": {"secret": "never returned"}
        }
        request_id = str(uuid.uuid4())
        result = {
            "contract_version": "1.0.0",
            "request_id": request_id,
            "operation_id": "instances.inspect",
            "state": "succeeded",
            "result": IES.safe_metadata(metadata),
            "evidence": {
                "provider_id": "incus-local",
                "request_id": request_id,
                "operation_id": "instances.inspect",
                "resource": {"kind": "instance", "reference": "default/guest"},
                "result_digest": IES.canonical_digest(metadata),
                "observed_at": stamp(timedelta(seconds=-1)),
                "verification": {
                    "method": "incus-api-readback",
                    "verified_at": stamp(timedelta(seconds=-1))
                }
            }
        }
        with patch.object(IES.uuid, "uuid4", return_value=uuid.UUID(request_id)), \
             patch.object(IES, "discover", return_value=({}, {})), \
             patch.object(IES, "request_json", return_value=result), \
             patch.object(IES, "incus_readback", return_value=metadata):
            accepted = IES.inspect("/run/ies/runtime.sock", "/var/lib/incus/unix.socket",
                                   "default", "guest", 5000)
        self.assertEqual(accepted, result)

        changed = dict(metadata)
        changed["status"] = "Stopped"
        with patch.object(IES.uuid, "uuid4", return_value=uuid.UUID(request_id)), \
             patch.object(IES, "discover", return_value=({}, {})), \
             patch.object(IES, "request_json", return_value=result), \
             patch.object(IES, "incus_readback", return_value=changed):
            with self.assertRaises(IES.ConsumerError):
                IES.inspect("/run/ies/runtime.sock", "/var/lib/incus/unix.socket",
                            "default", "guest", 5000)

    def test_digest_is_deterministic(self):
        self.assertEqual(
            IES.canonical_digest({"a": 1, "b": 2}),
            IES.canonical_digest({"b": 2, "a": 1})
        )


if __name__ == "__main__":
    unittest.main()
