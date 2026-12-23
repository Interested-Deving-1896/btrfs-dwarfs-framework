import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "integrations" / "overlay_engine"))
import compare


class ComparisonTests(unittest.TestCase):
    def test_three_way_classification(self):
        a, b, c = "a"*64, "b"*64, "c"*64
        base = {"same": a, "up": a, "local": a, "conflict": a, "gone": a}
        upstream = {"same": a, "up": b, "local": a, "conflict": b, "new": b}
        overlay = {"same": a, "up": a, "local": c, "conflict": c, "gone": a}
        report = compare.compare(base, upstream, overlay)
        kinds = {e["path"]: e["classification"] for e in report["entries"]}
        self.assertEqual(kinds, {"same": "unchanged", "up": "upstream-change",
                                 "local": "overlay-change", "conflict": "conflict",
                                 "gone": "upstream-change", "new": "upstream-change"})
        self.assertEqual(report["conflicts"], 1)
        self.assertFalse(report["writes_performed"])

    def test_converged_and_delete_conflict(self):
        a, b = "a"*64, "b"*64
        report = compare.compare({"x": a, "y": a}, {"x": b}, {"x": b, "y": b})
        self.assertEqual([e["classification"] for e in report["entries"]], ["converged", "conflict"])

    def test_invalid_inventory(self):
        for value in ({"../x": "a"*64}, {"/x": "a"*64}, {"x": "bad"}, {"a//b": "a"*64}, []):
            with self.assertRaises(ValueError):
                compare.inventory(value)

    def test_deterministic(self):
        self.assertEqual(compare.compare({}, {"z": "a"*64, "a": "b"*64}, {}),
                         compare.compare({}, {"a": "b"*64, "z": "a"*64}, {}))


if __name__ == "__main__":
    unittest.main()
