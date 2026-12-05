"""Tests for the BDFS tree manifest's local UAAPI digest schema reference."""
import importlib.util
import json
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bdfs-validate-manifests.py"
SPEC = importlib.util.spec_from_file_location("bdfs_validate_manifests", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def document(algorithm="sha-256"):
    value = "a" * 64
    return {
        "schema_version": "1.0",
        "manifest_id": "typed-tree",
        "root_kind": "repository-source",
        "entries": [{
            "path": "file.txt",
            "type": "file",
            "mode": "0644",
            "size": 1,
            "sha256": value,
            "content_digest": {
                "schema_version": "1.0",
                "algorithm": algorithm,
                "encoding": "hex-lower",
                "scope": "file",
                "canonicalization": "raw-bytes-v1",
                "subject": "file.txt",
                "value": value,
                "size_bytes": 1,
            },
        }],
    }


def validate(data):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "manifest.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return MODULE.validate_document(path, "tree")


def test_tree_schema_resolves_local_uaapi_digest_schema():
    assert validate(document()) == []


def test_tree_schema_rejects_digest_algorithm_downgrade():
    errors = validate(document("sha-1"))
    assert errors
