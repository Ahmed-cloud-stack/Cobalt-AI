import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "hardness_score", ROOT / "task-creator-kit/scripts/hardness-score.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class HardnessScoreCalibrationTests(unittest.TestCase):
    def score(self, name):
        task = ROOT / "tasks" / name
        return MODULE.score_task(task, str(task))

    def test_known_hard_anchors_clear_frontier_gate(self):
        for name in (
            "exact-coating-map",
            "compressed-recorder-search",
            "shutter-recorder-likelihood",
        ):
            with self.subTest(name=name):
                self.assertGreaterEqual(self.score(name).score, 80)

    def test_known_easy_or_burned_controls_are_rejected(self):
        for name in (
            "authenticated-oci-graph",
            "exact-absorbing-dag-audit",
            "irregular-gp-audits",
            "oci-layer-reconciler",
            "warehouse-correction-replay",
        ):
            with self.subTest(name=name):
                self.assertLess(self.score(name).score, 55)


if __name__ == "__main__":
    unittest.main()
