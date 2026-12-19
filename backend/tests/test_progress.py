"""Unit tests for progress pure logic."""

import importlib.util
import sys
import types
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

try:
    from app.modules.progress.logic import (
        last_n_ratings,
        latest_ratings,
        passed_practice,
        ready_for_driving,
        ready_for_ll,
        score,
        skill_trend,
    )
except ModuleNotFoundError:
    pkg = "app.modules.progress"
    for name in ("app", "app.modules", pkg):
        sys.modules.setdefault(name, types.ModuleType(name))
    for sub in ("config", "logic"):
        spec = importlib.util.spec_from_file_location(f"{pkg}.{sub}", BACKEND / f"app/modules/progress/{sub}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[f"{pkg}.{sub}"] = mod
        spec.loader.exec_module(mod)
    from app.modules.progress.logic import (
        last_n_ratings,
        latest_ratings,
        passed_practice,
        ready_for_driving,
        ready_for_ll,
        score,
        skill_trend,
    )


class TestProgressLogic(unittest.TestCase):
    def test_score_and_pass(self):
        self.assertEqual(score(9, 15), 60)
        self.assertEqual(score(12, 15), 80)
        self.assertEqual(score(0, 0), 0)
        self.assertTrue(passed_practice(60))
        self.assertFalse(passed_practice(59))

    def test_ready_for_ll(self):
        self.assertFalse(ready_for_ll([85]))
        self.assertFalse(ready_for_ll([85, 79]))
        self.assertTrue(ready_for_ll([60, 80, 87]))

    def test_latest_ratings_and_trend(self):
        notes = [
            {"ratings": {"1": 2, "2": 3}},
            {"ratings": {"1": 3, "3": 4}},
            {"ratings": {"1": 4, "2": 2}},
        ]
        self.assertEqual(latest_ratings(notes), {1: 4, 2: 2, 3: 4})
        self.assertEqual(last_n_ratings(notes, 3), {1: [2, 3, 4], 2: [3, 2], 3: [4]})
        self.assertEqual(skill_trend([2, 3, 4]), "up")
        self.assertEqual(skill_trend([3, 2]), "down")
        self.assertEqual(skill_trend([4]), "flat")

    def test_ready_for_driving(self):
        critical = [5, 6, 7]
        ratings_ok = {5: 4, 6: 4, 7: 5}
        ratings_low = {5: 4, 6: 3, 7: 5}
        self.assertTrue(ready_for_driving(12, ratings_ok, critical, ll_ok=True))
        self.assertFalse(ready_for_driving(11, ratings_ok, critical, ll_ok=True))
        self.assertFalse(ready_for_driving(12, ratings_low, critical, ll_ok=True))
        self.assertFalse(ready_for_driving(12, ratings_ok, critical, ll_ok=False))


if __name__ == "__main__":
    unittest.main()
