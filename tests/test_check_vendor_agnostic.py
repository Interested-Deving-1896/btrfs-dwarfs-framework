"""Unit tests for the vendor agnosticism scanner."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

scanner_path = Path(__file__).resolve().parents[1] / "scripts" / "check-vendor-agnostic.py"
spec = importlib.util.spec_from_file_location("check_vendor_agnostic", scanner_path)
if spec is None or spec.loader is None:
    raise RuntimeError(f"cannot load scanner module: {scanner_path}")
scanner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scanner)


class ScanTextTests(unittest.TestCase):
    def test_generic_shell_and_language_fallbacks_are_allowed(self):
        source = """
MIRROR_URL="${MIRROR_URL:-https://packages.example.org/stable}"
const channel = config.channel ?? "stable";
const endpoint = config.endpoint || "https://api.example.org";
"""
        self.assertEqual(scanner.scan_text(source), [])

    def test_shell_distro_default_is_rejected(self):
        findings = scanner.scan_text('OS_RELEASE="${OS_RELEASE:-ubuntu}"')
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0][1], "shell-default")
        self.assertEqual(findings[0][2], "ubuntu")

    def test_distro_specific_url_is_rejected(self):
        findings = scanner.scan_text('MIRROR="${MIRROR:-https://archive.ubuntu.com/ubuntu}"')
        self.assertEqual(len(findings), 1)
        self.assertIn("archive.ubuntu.com", findings[0][2])

    def test_yaml_or_fallback_is_rejected(self):
        findings = scanner.scan_text('mirror: ${{ vars.MIRROR }} || "https://deb.debian.org/debian"')
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0][1], "or-fallback")

    def test_typescript_nullish_mirrorlist_path_is_rejected(self):
        findings = scanner.scan_text('const mirrors = config.mirrors ?? "/etc/pacman.d/mirrorlist";')
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0][1], "nullish-fallback")

    def test_comments_and_non_fallback_strings_are_ignored(self):
        source = """
# Example only: ${OS_RELEASE:-ubuntu}
// Example only: value ?? "debian"
/* Example only: value || "fedora" */
const documentation = "Ubuntu users can read the setup guide";
"""
        self.assertEqual(scanner.scan_text(source), [])

    def test_tree_scans_supported_source_extensions_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "adapter.sh").write_text('OS="${OS:-fedora}"', encoding="utf-8")
            (root / "notes.md").write_text('OS="${OS:-ubuntu}"', encoding="utf-8")
            findings = scanner.scan_tree(root)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0][0].name, "adapter.sh")


if __name__ == "__main__":
    unittest.main()
