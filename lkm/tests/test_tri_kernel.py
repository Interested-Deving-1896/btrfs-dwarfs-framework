"""Unit tests for the fail-closed tri-kernel profile contract."""
import unittest

from lkm.core.tri_kernel import (
    TriKernelProfileError,
    protected_provider_ids,
    validate_profile,
)


def profile(status="draft"):
    roles = [
        ("primary", "liqxanmod", "https://github.com/Interested-Deving-1896/liqxanmod"),
        ("fallback_1", "liquorix", "https://github.com/Interested-Deving-1896/liquorix-unified-kernel"),
        ("fallback_2", "xanmod", "https://github.com/Interested-Deving-1896/xanmod-unified-kernel"),
    ]
    return {
        "schema_version": 1,
        "profile_id": "bdfs-liqxanmod-tri-kernel",
        "status": status,
        "roles": [
            {
                "role": role,
                "provider_id": provider,
                "source_repo": repo,
                "source_commit": "a" * 40 if status == "active" else None,
                "artifact_sha256": "b" * 64 if status == "active" else None,
                "package_names": ["linux-image-test"] if status == "active" else [],
            }
            for role, provider, repo in roles
        ],
    }


class TriKernelProfileTests(unittest.TestCase):
    def test_draft_profile_is_valid_but_not_activated(self):
        self.assertEqual(validate_profile(profile())["status"], "draft")

    def test_active_profile_requires_pinned_artifacts(self):
        candidate = profile("active")
        candidate["roles"][0]["artifact_sha256"] = None
        with self.assertRaises(TriKernelProfileError):
            validate_profile(candidate)

    def test_role_order_is_fixed(self):
        candidate = profile()
        candidate["roles"][0], candidate["roles"][1] = candidate["roles"][1], candidate["roles"][0]
        with self.assertRaises(TriKernelProfileError):
            validate_profile(candidate)

    def test_provider_identity_is_not_inferred(self):
        candidate = profile()
        candidate["roles"][0]["provider_id"] = "xanmod"
        with self.assertRaises(TriKernelProfileError):
            validate_profile(candidate)

    def test_source_repository_is_pinned_per_role(self):
        candidate = profile()
        candidate["roles"][0]["source_repo"] = "https://github.com/other/project"
        with self.assertRaises(TriKernelProfileError):
            validate_profile(candidate)

    def test_only_active_profile_protects_providers(self):
        import json
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps(profile("draft")), encoding="utf-8")
            self.assertEqual(protected_provider_ids(path), frozenset())
            path.write_text(json.dumps(profile("active")), encoding="utf-8")
            self.assertEqual(
                protected_provider_ids(path),
                frozenset({"liqxanmod", "liquorix", "xanmod"}),
            )


if __name__ == "__main__":
    unittest.main()
