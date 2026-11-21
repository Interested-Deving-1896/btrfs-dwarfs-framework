import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).parents[2]
MODULE_PATH = ROOT / "environments" / "incus-engine-subsystem" / "validate.py"
SPEC = importlib.util.spec_from_file_location("incus_engine_profile_validate", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class IncusEngineProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = json.loads(
            (ROOT / "environments" / "incus-engine-subsystem" / "profile.json").read_text()
        )

    def test_profile_is_valid_and_discovery_only(self):
        self.assertEqual(MODULE.validate(self.profile), [])

    def test_all_platform_lanes_are_distinct(self):
        platforms = [group["platform"] for group in self.profile["componentGroups"]]
        self.assertEqual(len(platforms), len(set(platforms)))
        self.assertEqual(set(platforms), MODULE.EXPECTED_PLATFORMS)

    def test_duplicate_platform_lane_is_rejected(self):
        profile = json.loads(json.dumps(self.profile))
        profile["componentGroups"].append(dict(profile["componentGroups"][0]))
        self.assertTrue(any("platform lane" in error for error in MODULE.validate(profile)))

    def test_wrong_host_context_is_rejected(self):
        profile = json.loads(json.dumps(self.profile))
        profile["hostContext"]["profileId"] = "other-linux"
        self.assertTrue(any("KDE Neon" in error for error in MODULE.validate(profile)))

    def test_unpinned_source_is_explicit(self):
        profile = json.loads(json.dumps(self.profile))
        profile["source"]["revisionStatus"] = "pinned"
        self.assertTrue(any("unpinned" in error for error in MODULE.validate(profile)))

    def test_build_and_publication_remain_disabled(self):
        profile = json.loads(json.dumps(self.profile))
        profile["capabilities"]["build"] = True
        self.assertTrue(any("build must remain disabled" in error for error in MODULE.validate(profile)))


if __name__ == "__main__":
    unittest.main()
