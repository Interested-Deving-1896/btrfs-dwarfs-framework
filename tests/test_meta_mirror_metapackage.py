import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "meta_mirror_metapackage.py"
SPEC = importlib.util.spec_from_file_location("meta_mirror_metapackage", SCRIPT)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)

REV, DIGEST = "a" * 40, "b" * 64

def component(owner="org", name="repo", revision=REV):
    manifest = {
        "schema_version": 1,
        "format": module.PACKAGE_FORMAT,
        "namespace": module.NAMESPACE,
        "status": "eligible",
        "repository": {"provider":"github","owner":owner,"name":name,"canonical_url":f"https://github.com/{owner}/{name}"},
        "source_revision": revision,
        "assembly_sha256": DIGEST,
        "full_pipeline_run_id": "pipeline-1",
        "mirror_run_id": "mirror-1",
        "rust_artifact_sha256": DIGEST,
        "trust": {"status":"verified","verifier_id":"trusted-ci","statement_sha256":DIGEST},
        "publication": {"published":False,"namespace_mutated":False,"provider_write":False},
        "merge": {"requested":False,"authorized":False},
    }
    manifest["package_id"] = module.expected_package_id(manifest)
    return manifest

class MetapackageTests(unittest.TestCase):
    def test_composes_verified_components(self):
        result=module.compose([component(),component("org2","repo2")],"kde.neon.core","KDE Neon Core")
        self.assertTrue(result["all_components_verified"])
        self.assertFalse(result["publication"]["published"])
        self.assertEqual(2,len(result["components"]))
    def test_deterministic_regardless_of_input_order(self):
        a,b=component(),component("org2","repo2")
        x=module.compose([a,b],"kde.neon.core","KDE Neon Core")
        y=module.compose([b,a],"kde.neon.core","KDE Neon Core")
        self.assertEqual(x["metapackage_id"],y["metapackage_id"])
        self.assertEqual(x["component_set_sha256"],y["component_set_sha256"])
    def test_rejects_blocked_component(self):
        p=component();p["status"]="blocked"
        with self.assertRaisesRegex(ValueError,"not eligible"): module.compose([p],"kde.core","KDE Core")
    def test_rejects_package_identity_mismatch(self):
        p=component();p["package_id"]="c"*64
        with self.assertRaisesRegex(ValueError,"does not match"): module.compose([p],"kde.core","KDE Core")
    def test_rejects_untrusted_component(self):
        p=component();p["trust"]["status"]="unverified"
        with self.assertRaisesRegex(ValueError,"trusted evidence"): module.compose([p],"kde.core","KDE Core")
    def test_rejects_missing_full_pipeline_provenance(self):
        p=component();p["full_pipeline_run_id"]=""
        with self.assertRaisesRegex(ValueError,"full_pipeline_run_id"): module.compose([p],"kde.core","KDE Core")
    def test_rejects_publication_flags(self):
        p=component();p["publication"]["published"]=True
        with self.assertRaisesRegex(ValueError,"publication/mutation"): module.compose([p],"kde.core","KDE Core")
    def test_rejects_duplicate_components(self):
        p=component()
        with self.assertRaisesRegex(ValueError,"duplicate component"): module.compose([p,p],"kde.core","KDE Core")
    def test_rejects_empty_collection(self):
        with self.assertRaisesRegex(ValueError,"at least one"): module.compose([],"kde.core","KDE Core")
    def test_rejects_invalid_collection_id(self):
        with self.assertRaisesRegex(ValueError,"collection_id"): module.compose([component()],"KDE Core","KDE Core")
    def test_rejects_invalid_source_revision(self):
        p=component(revision="bad")
        with self.assertRaisesRegex(ValueError,"source_revision"): module.compose([p],"kde.core","KDE Core")
    def test_compatibility_metadata_is_deterministic(self):
        result=module.compose([component()],"kde.core","KDE Core",architectures=["arm64","amd64","amd64"],editions=["neon-user"])
        self.assertEqual(["amd64","arm64"],result["compatibility"]["architectures"])

if __name__ == "__main__":
    unittest.main()


    def test_unicode_repository_identity_uses_fsa_canonical_json_rules(self):
        p=component(owner="org",name="repo")
        p["repository"]["canonical_url"]="https://example.invalid/caf\u00e9"
        p["package_id"]=module.expected_package_id(p)
        self.assertEqual([],module.validate_component(p))
