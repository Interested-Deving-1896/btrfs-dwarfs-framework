import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "integrations" / "agnostic-sovereign-network-engine" / "source.lock.json"
README = LOCK.with_name("README.md")


class AgnosticSovereignNetworkEngineContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lock = json.loads(LOCK.read_text(encoding="utf-8"))
        cls.readme = README.read_text(encoding="utf-8")

    def test_schema_and_engine_identity(self):
        self.assertEqual(self.lock["schema_version"], "1.0.0")
        self.assertEqual(self.lock["engine_id"], "asne")
        self.assertEqual(self.lock["engine"], "Agnostic Sovereign Network Engine")

    def test_all_user_supplied_sources_are_recorded(self):
        repositories = {item["repository"] for item in self.lock["source_inventory"]}
        expected = {
            "linodefs", "linode-cli", "edge-lke-gateway",
            "Cloudflare-Bybass-CDP-Chromium", "setup-warp",
            "Git-Worker-Mirror", "Cloudflare-Block", "awesome-ipfs",
            "elizaos-plugin-edwin", "radio-ipfs-ens", "ipfscloud-web",
            "DBP", "go-multiverse", "adrift", "orbis-go", "packhub",
            "AstrogenAI", "HawkeyeAI", "openlab-openos", "chain",
            "TokenVault", "alt-core", "Akita-Meshtastic-IPFS-Plugin",
            "chainlink", "Cloudflare-WARP-action", "ClaudeEarnSelf-runtime",
        }
        for name in expected:
            self.assertIn(
                f"https://github.com/Interested-Deving-1896/{name}",
                repositories,
            )
        self.assertIn("https://github.com/zerotier", repositories)
        self.assertIn("https://github.com/meshtastic", repositories)

    def test_browser_challenge_evasion_is_excluded(self):
        item = next(
            item for item in self.lock["source_inventory"]
            if item["repository"].endswith("/Cloudflare-Bybass-CDP-Chromium")
        )
        self.assertEqual(item["admission_status"], "excluded")
        self.assertIn("excluded", self.readme.lower())

    def test_no_unreviewed_source_is_treated_as_qualified(self):
        for item in self.lock["source_inventory"]:
            self.assertIsNone(item["revision"])
            self.assertEqual(item["license_review"], "pending")
            self.assertEqual(item["security_review"], "pending")

    def test_fail_closed_and_no_implicit_mutations(self):
        policy = self.lock["repository_policy"]
        self.assertEqual(policy["network_access"], "Disabled by default; explicit egress, DNS, routes, peers, providers and credentials required")
        self.assertIn("Plan-only by default", policy["mutations"])
        qualification = self.lock["qualification"]
        self.assertEqual(qualification["status"], "inventory-only")
        self.assertFalse(qualification["live_network_changes"])
        self.assertFalse(qualification["production_deployment"])

    def test_required_capability_domains_exist(self):
        domains = {item["id"] for item in self.lock["capability_domains"]}
        self.assertTrue({
            "cloud-control", "overlay-connectivity", "edge-delivery",
            "decentralized-content", "distributed-storage",
            "network-security", "network-intelligence",
        }.issubset(domains))


if __name__ == "__main__":
    unittest.main()
