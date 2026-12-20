"""Offline ARPE job/artifact contract and fake-builder conformance tests."""
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "arpe_contract.py"
SPEC = importlib.util.spec_from_file_location("arpe_contract", SCRIPT)
assert SPEC and SPEC.loader
arpe_contract = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(arpe_contract)

ROOT = Path(__file__).resolve().parents[1]
JOB_FIXTURE = ROOT / "fixtures" / "arpe" / "build-job-valid-v1.json"
ARTIFACT_FIXTURE = ROOT / "fixtures" / "arpe" / "artifact-manifest-valid-v1.json"
KPORT_MANIFEST_FIXTURE = ROOT / "fixtures" / "arpe" / "kport-release-manifest-v1.json"


class ArpeContractTests(unittest.TestCase):
    def load_job(self):
        return json.loads(JOB_FIXTURE.read_text(encoding="utf-8"))

    def test_kport_release_manifest_maps_to_bdfs_job_by_exact_bytes(self):
        raw = KPORT_MANIFEST_FIXTURE.read_bytes()
        source_manifest = json.loads(raw)
        job = self.load_job()
        self.assertEqual(source_manifest["engine"], "KPort ARPE")
        self.assertEqual(job["source"]["repository"], source_manifest["source_url"])
        self.assertEqual(job["source"]["commit"], source_manifest["resolved_commit"])
        self.assertEqual(job["source"]["tree_sha"], source_manifest["resolved_tree"])
        self.assertEqual(
            job["source"]["source_manifest_sha256"],
            hashlib.sha256(raw).hexdigest(),
        )

    def test_versioned_fake_job_fixture_is_valid(self):
        self.assertEqual(arpe_contract.validate_job(self.load_job()), [])

    def test_job_rejects_execution_authorization_network_and_host_writes(self):
        for field, value in (
            ("execution_authorized", True),
            ("isolation", {"sandbox": "fixture-only", "network": True, "secrets": "none", "host_writes": False}),
            ("isolation", {"sandbox": "fixture-only", "network": False, "secrets": "injected", "host_writes": False}),
            ("isolation", {"sandbox": "fixture-only", "network": False, "secrets": "none", "host_writes": True}),
        ):
            job = self.load_job()
            job[field] = value
            self.assertTrue(arpe_contract.validate_job(job), field)

    def test_job_accepts_full_sha256_git_object_ids(self):
        job = self.load_job()
        job["source"]["commit"] = "a" * 64
        job["source"]["tree_sha"] = "b" * 64
        self.assertEqual(arpe_contract.validate_job(job), [])

    def test_job_rejects_credentials_and_unpinned_source_or_recipe(self):
        job = self.load_job()
        job["source"]["repository"] = "https://user:secret@example.invalid/source.git"
        job["source"]["commit"] = "main"
        job["recipe"]["sha256"] = "not-a-digest"
        errors = arpe_contract.validate_job(job)
        self.assertTrue(any("embedded credentials" in error for error in errors))
        self.assertTrue(any("full 40- or 64-character" in error for error in errors))
        self.assertTrue(any("recipe.sha256" in error for error in errors))

    def test_job_rejects_unknown_fields_and_boolean_resource_limits(self):
        job = self.load_job()
        job["unexpected"] = True
        job["resource_limits"]["timeout_seconds"] = True
        errors = arpe_contract.validate_job(job)
        self.assertTrue(any("exactly the v1 contract fields" in error for error in errors))
        self.assertTrue(any("positive integers" in error for error in errors))

    def test_artifact_fixture_is_valid_but_not_release_eligible(self):
        artifact = json.loads(ARTIFACT_FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(arpe_contract.validate_artifact_manifest(artifact), [])
        artifact["qualification"]["release_eligible"] = True
        self.assertTrue(arpe_contract.validate_artifact_manifest(artifact))

    def test_artifact_manifest_rejects_embedded_source_credentials(self):
        artifact = json.loads(ARTIFACT_FIXTURE.read_text(encoding="utf-8"))
        artifact["source"]["repository"] = "https://user:secret@example.invalid/source.git"
        errors = arpe_contract.validate_artifact_manifest(artifact)
        self.assertTrue(any("embedded credentials" in error for error in errors))

    def test_fake_builder_produces_fixture_only_manifest_and_verifies_bytes(self):
        job = self.load_job()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "Cargo.toml").write_text("[package]\nname='fixture'\n", encoding="utf-8")
            (source / "src").mkdir()
            (source / "src" / "main.rs").write_text("fn main() {}\n", encoding="utf-8")
            output = root / "artifact"
            manifest = arpe_contract.fake_build(job, source, output)
            self.assertEqual(manifest["qualification"], {"status": "fixture_only", "release_eligible": False})
            self.assertEqual(manifest["signing"], "not_performed")
            self.assertEqual(manifest["publication"], "not_performed")
            self.assertEqual(arpe_contract.verify_artifact_manifest(manifest, output), [])

    def test_fake_builder_refuses_output_outside_temporary_directory(self):
        job = self.load_job()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            source.mkdir()
            (source / "main.rs").write_text("fn main() {}\\n", encoding="utf-8")
            output = ROOT / "arpe-unsafe-test-output"
            with self.assertRaisesRegex(ValueError, "temporary directory"):
                arpe_contract.fake_build(job, source, output)
            self.assertFalse(output.exists())

    def test_fake_builder_output_tampering_and_extra_files_are_detected(self):
        job = self.load_job()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "main.rs").write_text("fn main() {}\n", encoding="utf-8")
            output = root / "artifact"
            manifest = arpe_contract.fake_build(job, source, output)
            (output / "fixture-output.json").write_text("tampered", encoding="utf-8")
            (output / "extra.bin").write_bytes(b"extra")
            errors = arpe_contract.verify_artifact_manifest(manifest, output)
            self.assertTrue(any("file set" in error for error in errors))
            self.assertTrue(any("SHA-256 mismatch" in error for error in errors))

    def test_artifact_verifier_rejects_symlinked_output_parent(self):
        job = self.load_job()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "main.rs").write_text("fn main() {}\\n", encoding="utf-8")
            output = root / "artifact"
            manifest = arpe_contract.fake_build(job, source, output)
            outside = root / "outside"
            outside.mkdir()
            (outside / "secret").write_text("not an artifact", encoding="utf-8")
            (output / "link").symlink_to(outside, target_is_directory=True)
            manifest["outputs"] = [{
                "path": "link/secret",
                "size_bytes": len("not an artifact"),
                "sha256": "f" * 64,
            }]
            errors = arpe_contract.verify_artifact_manifest(manifest, output)
            self.assertTrue(any("symlink" in error for error in errors))

    def test_artifact_verifier_detects_persisted_manifest_tampering(self):
        job = self.load_job()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "main.rs").write_text("fn main() {}\\n", encoding="utf-8")
            output = root / "artifact"
            manifest = arpe_contract.fake_build(job, source, output)
            (output / "artifact-manifest.json").write_text("{}\\n", encoding="utf-8")
            errors = arpe_contract.verify_artifact_manifest(manifest, output)
            self.assertTrue(any("persisted artifact manifest differs" in error for error in errors))

    def test_source_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            outside = root / "outside"
            outside.write_text("secret", encoding="utf-8")
            (source / "linked").symlink_to(outside)
            with self.assertRaises(ValueError):
                arpe_contract.inventory_source(source)

    def test_artifact_paths_cannot_escape_or_duplicate(self):
        artifact = json.loads(ARTIFACT_FIXTURE.read_text(encoding="utf-8"))
        artifact["outputs"][0]["path"] = "../outside"
        self.assertTrue(any("safe relative path" in error for error in arpe_contract.validate_artifact_manifest(artifact)))
        artifact["outputs"][0]["path"] = "fixture-output.json"
        artifact["outputs"].append(dict(artifact["outputs"][0]))
        self.assertTrue(any("duplicated" in error for error in arpe_contract.validate_artifact_manifest(artifact)))


if __name__ == "__main__":
    unittest.main()
