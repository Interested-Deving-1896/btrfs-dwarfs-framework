"""Offline schema and provenance tests for the BDFS integration registry."""
import copy, importlib.util, json, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SCRIPT=ROOT/"scripts/bdfs-validate-integration-registry.py"
SPEC=importlib.util.spec_from_file_location("bdfs_integration_registry_validator",SCRIPT)
MODULE=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(MODULE)
SCHEMA=ROOT/"integrations/registry/integration-manifest.schema.json"
def fixture():
    sha="a"*40; commit="b"*40
    return {"schema_version":"1.0.0","registry_version":"1.0.0","consumer_repository":"Interested-Deving-1896/btrfs-dwarfs-framework",
    "inventory_source":{"commit":commit,"tree_sha":"c"*40,"gitmodules_blob_sha":"d"*40},
    "source_manifest":{"repository":"Interested-Deving-1896/fork-sync-all","path":"config/origins-source-manifest.json","commit":"e"*40,"blob_sha":"f"*40,"schema_version":"1.0.0","provenance_status":"proposed"},
    "integrations":[{"source_id":"integrations.example","submodule_path":"integrations/example","pinned_revision":sha,"adapter_path":None,"license_spdx":None,"supported_platforms":[],"supported_architectures":[],"artifact_roles":["upstream_source"],"lifecycle":"needs_review","evidence":{"inventory_commit":commit,"gitlink_sha":sha}}]}
class RegistrySchemaTests(unittest.TestCase):
    def validate(self,data):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"registry.json"; path.write_text(json.dumps(data),encoding="utf-8")
            return MODULE.validate_document(path,SCHEMA)
    def test_accepts_explicitly_unreviewed_inventory(self):
        self.assertEqual([],self.validate(fixture()))
    def test_rejects_mutable_git_ref(self):
        data=fixture(); data["integrations"][0]["pinned_revision"]="main"
        self.assertTrue(self.validate(data))
    def test_rejects_pin_evidence_mismatch(self):
        data=fixture(); data["integrations"][0]["evidence"]["gitlink_sha"]="9"*40
        self.assertTrue(any("gitlink_sha" in x for x in self.validate(data)))
    def test_rejects_duplicate_source_id(self):
        data=fixture(); data["integrations"].append(copy.deepcopy(data["integrations"][0]))
        self.assertTrue(any("duplicate source_id" in x for x in self.validate(data)))
    def test_rejects_accepted_without_adapter_license_and_compatibility(self):
        data=fixture(); data["integrations"][0]["lifecycle"]="accepted"
        self.assertTrue(any("validated/accepted" in x for x in self.validate(data)))
    def test_rejects_unexpected_properties(self):
        data=fixture(); data["integrations"][0]["token"]="never"
        self.assertTrue(self.validate(data))
    def test_rejects_traversal_adapter_path(self):
        data=fixture(); data["integrations"][0]["adapter_path"]="integrations/../secret"
        self.assertTrue(any("traversal-free" in x for x in self.validate(data)))
if __name__=="__main__": unittest.main()
