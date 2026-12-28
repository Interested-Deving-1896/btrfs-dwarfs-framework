#!/usr/bin/env python3
"""Read-only verifier and ingestion planner for BDFS Store handoff envelopes."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path, PurePosixPath

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"


def canonical_sha256(value: dict) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def safe_artifact(root: Path, relative: str) -> Path:
    rel = PurePosixPath(relative)
    if rel.is_absolute() or not rel.parts or ".." in rel.parts or "\\" in relative:
        raise ValueError("artifact path is not a safe relative POSIX path")
    root = root.resolve(strict=True)
    candidate = root.joinpath(*rel.parts)
    current = root
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("artifact path contains a symlink")
    resolved = candidate.resolve(strict=True)
    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise ValueError("artifact path escapes the supplied root or is not a regular file")
    return resolved


def verify(handoff: dict, artifact_root: Path) -> dict:
    schema = json.loads((CONTRACTS / "bdfs-store-handoff.schema.json").read_text(encoding="utf-8"))
    manifest_schema = json.loads((CONTRACTS / "package-manifest.schema.json").read_text(encoding="utf-8"))
    schema["properties"]["package_manifest"] = manifest_schema
    Draft202012Validator.check_schema(schema)
    errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(handoff))
    if errors:
        raise ValueError("handoff schema invalid: " + "; ".join(e.message for e in errors))

    manifest = handoff["package_manifest"]
    if canonical_sha256(manifest) != handoff["manifest_sha256"]:
        raise ValueError("manifest SHA-256 mismatch")
    if handoff["producer"]["recipe_sha256"] != manifest["recipe"]["sha256"]:
        raise ValueError("producer recipe digest does not match manifest")

    artifact = handoff["artifact"]
    matches = [a for a in manifest["artifacts"] if a.get("path") == artifact["path"] and a.get("sha256") == artifact["sha256"]]
    if len(matches) != 1:
        raise ValueError("handoff artifact must bind to exactly one manifest artifact")
    manifest_artifact = matches[0]
    for field in ("format", "architecture", "abi", "size_bytes"):
        if manifest_artifact.get(field) != artifact.get(field):
            raise ValueError(f"artifact {field} differs from manifest")
    target_map = {"os": "target_os", "distribution": "distribution", "release": "distribution_release",
                  "architecture": "architecture", "abi": "abi", "libc": "libc"}
    for target_field, artifact_field in target_map.items():
        if manifest_artifact.get(artifact_field) != handoff["target"].get(target_field):
            raise ValueError(f"target tuple mismatch: {target_field}")

    path = safe_artifact(artifact_root, artifact["path"])
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    actual_digest = digest.hexdigest()
    if actual_digest != artifact["sha256"]:
        raise ValueError("artifact byte SHA-256 mismatch")
    if size != artifact["size_bytes"]:
        raise ValueError("artifact byte size mismatch")

    return {
        "status": "verified-for-planning",
        "producer": handoff["producer"]["system"],
        "consumer": handoff["consumer"]["system"],
        "package": manifest["package"]["name"],
        "version": manifest["package"]["version"],
        "target": handoff["target"],
        "artifact": {"path": artifact["path"], "sha256": actual_digest, "size_bytes": size},
        "next_action": "eligible-for-separately-authorized-immutable-store-ingestion",
        "performed": False,
        "store_write": False,
        "installation": False,
        "activation": False,
        "signature_or_attestation": False,
        "note": "Local bytes and handoff metadata verified only; this report is not Store receipt, ingestion, package qualification, or runtime evidence."
    }


def self_test() -> None:
    handoff_path = CONTRACTS / "examples/kport-bdfs-store-handoff.json"
    base = json.loads(handoff_path.read_text(encoding="utf-8"))
    payload = b"x" * 1024

    class PlannerTests(unittest.TestCase):
        def setUp(self):
            self.tmp = tempfile.TemporaryDirectory()
            self.root = Path(self.tmp.name)
            self.handoff = json.loads(json.dumps(base))
            rel = self.handoff["artifact"]["path"]
            target = self.root / rel
            target.parent.mkdir(parents=True)
            target.write_bytes(payload)
            digest = hashlib.sha256(payload).hexdigest()
            self.handoff["artifact"]["sha256"] = digest
            self.handoff["package_manifest"]["artifacts"][0]["sha256"] = digest
            self.handoff["manifest_sha256"] = canonical_sha256(self.handoff["package_manifest"])

        def tearDown(self):
            self.tmp.cleanup()

        def test_positive_plan_is_read_only(self):
            report = verify(self.handoff, self.root)
            self.assertEqual(report["status"], "verified-for-planning")
            self.assertFalse(report["store_write"])
            self.assertFalse(report["installation"])
            self.assertFalse(report["activation"])

        def test_missing_artifact_fails(self):
            (self.root / self.handoff["artifact"]["path"]).unlink()
            with self.assertRaises((ValueError, FileNotFoundError)):
                verify(self.handoff, self.root)

        def test_wrong_artifact_digest_fails(self):
            self.handoff["artifact"]["sha256"] = "0" * 64
            self.handoff["package_manifest"]["artifacts"][0]["sha256"] = "0" * 64
            self.handoff["manifest_sha256"] = canonical_sha256(self.handoff["package_manifest"])
            with self.assertRaisesRegex(ValueError, "byte SHA-256"):
                verify(self.handoff, self.root)

        def test_wrong_artifact_size_fails(self):
            self.handoff["artifact"]["size_bytes"] += 1
            self.handoff["package_manifest"]["artifacts"][0]["size_bytes"] += 1
            self.handoff["manifest_sha256"] = canonical_sha256(self.handoff["package_manifest"])
            with self.assertRaisesRegex(ValueError, "byte size"):
                verify(self.handoff, self.root)

        def test_manifest_digest_tampering_fails(self):
            self.handoff["manifest_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "manifest SHA-256"):
                verify(self.handoff, self.root)

        def test_target_tuple_mismatch_fails(self):
            self.handoff["target"]["architecture"] = "aarch64"
            with self.assertRaisesRegex(ValueError, "target tuple"):
                verify(self.handoff, self.root)

        def test_path_traversal_fails(self):
            self.handoff["artifact"]["path"] = "../escape"
            with self.assertRaisesRegex(ValueError, "safe relative"):
                verify(self.handoff, self.root)

        def test_symlink_fails(self):
            rel = self.handoff["artifact"]["path"]
            target = self.root / rel
            target.unlink()
            target.symlink_to(self.root / "outside")
            (self.root / "outside").write_bytes(payload)
            with self.assertRaisesRegex(ValueError, "symlink"):
                verify(self.handoff, self.root)

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(PlannerTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handoff", type=Path, help="handoff JSON envelope")
    parser.add_argument("--artifact-root", type=Path, help="trusted root containing the received artifact bytes")
    parser.add_argument("--self-test", action="store_true", help="run synthetic, temporary-directory tests")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    if not args.handoff or not args.artifact_root:
        parser.error("--handoff and --artifact-root are required unless --self-test is used")
    handoff = json.loads(args.handoff.read_text(encoding="utf-8"))
    print(json.dumps(verify(handoff, args.artifact_root), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(f"ingestion plan blocked: {error}")
