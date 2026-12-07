import unittest
from scripts.bdfs_version_pin_evidence import build_evidence, parse_gitlinks, parse_gitmodules

MODULES = """[submodule "alpha"]
 path = integrations/alpha
 url = https://example.invalid/alpha.git
[submodule "beta"]
 path = integrations/nested/beta
 url = https://example.invalid/beta.git
"""
TREE = """160000 commit aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\tintegrations/alpha
160000 commit bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\tintegrations/orphan
"""

class GitlinkEvidenceTests(unittest.TestCase):
    def test_declared_gitlink_is_pinned_and_retains_url(self):
        result = build_evidence(MODULES, TREE, "c" * 40)
        alpha = next(x for x in result["submodules"] if x["path"] == "integrations/alpha")
        self.assertEqual(alpha["url"], "https://example.invalid/alpha.git")
        self.assertEqual(alpha["gitlink_commit"], "a" * 40)
        self.assertEqual(alpha["status"], "pinned")
        self.assertEqual(alpha["repository_revision"], "c" * 40)
    def test_missing_gitlink_is_not_inferred(self):
        result = build_evidence(MODULES, TREE.splitlines()[0], "d" * 40)
        beta = next(x for x in result["submodules"] if x["path"] == "integrations/nested/beta")
        self.assertIsNone(beta["gitlink_commit"])
        self.assertEqual(beta["status"], "missing_gitlink")
    def test_undeclared_gitlink_is_reported(self):
        result = build_evidence(MODULES, TREE, "e" * 40)
        orphan = next(x for x in result["submodules"] if x["path"] == "integrations/orphan")
        self.assertEqual(orphan["status"], "undeclared_gitlink")
    def test_duplicate_paths_rejected(self):
        with self.assertRaises(ValueError):
            parse_gitmodules('[submodule "a"]\n path = same\n url = https://a\n[submodule "b"]\n path = same\n url = https://b\n')
    def test_gitlink_parser_ignores_regular_blobs(self):
        links = parse_gitlinks("100644 blob deadbeef\tREADME.md\n160000 commit " + "f"*40 + "\tmodules/x")
        self.assertEqual(list(links), ["modules/x"])

if __name__ == "__main__":
    unittest.main()
