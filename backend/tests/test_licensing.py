"""Unit tests for licensing pure logic."""

import importlib.util
import sys
import types
import unittest
from datetime import date
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

try:
    from app.modules.licensing.logic import (
        alert_level,
        can_book_test,
        compute_auto_stage,
        days_left,
        earliest_test_date,
        ll_expiry,
        next_course_suggestion,
        proposed_retest_date,
    )
except ModuleNotFoundError:
    pkg = "app.modules.licensing"
    for name in ("app", "app.modules", pkg):
        sys.modules.setdefault(name, types.ModuleType(name))
    for sub in ("config", "logic"):
        spec = importlib.util.spec_from_file_location(f"{pkg}.{sub}", BACKEND / f"app/modules/licensing/{sub}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[f"{pkg}.{sub}"] = mod
        spec.loader.exec_module(mod)
    from app.modules.licensing.logic import (
        alert_level,
        can_book_test,
        compute_auto_stage,
        days_left,
        earliest_test_date,
        ll_expiry,
        next_course_suggestion,
        proposed_retest_date,
    )


class TestLicensingLogic(unittest.TestCase):
    def test_earliest_test_date_and_expiry(self):
        issue = date(2026, 1, 10)
        self.assertEqual(earliest_test_date(issue), date(2026, 2, 9))
        self.assertEqual(ll_expiry(issue), date(2026, 7, 10))

    def test_ll_expiry_clamps_end_of_month(self):
        self.assertEqual(ll_expiry(date(2025, 8, 31)), date(2026, 2, 28))

    def test_alert_levels(self):
        self.assertEqual(alert_level(6), "red")
        self.assertEqual(alert_level(7), "red")
        self.assertEqual(alert_level(8), "amber")
        self.assertEqual(alert_level(30), "amber")
        self.assertEqual(alert_level(31), "ok")

    def test_days_left(self):
        self.assertEqual(days_left(date(2026, 5, 10), date(2026, 5, 4)), 6)
        self.assertEqual(days_left(date(2026, 5, 1), date(2026, 5, 4)), -3)

    def test_can_book_test_boundaries(self):
        issue = date(2026, 1, 1)
        # earliest = 2026-01-31, expiry = 2026-07-01
        self.assertFalse(can_book_test(issue, date(2026, 1, 30), date(2026, 1, 15)))  # day 29
        self.assertTrue(can_book_test(issue, date(2026, 1, 31), date(2026, 1, 15)))   # day 30
        self.assertTrue(can_book_test(issue, date(2026, 7, 1), date(2026, 6, 1)))     # expiry day
        self.assertFalse(can_book_test(issue, date(2026, 7, 2), date(2026, 6, 1)))    # after expiry
        self.assertFalse(can_book_test(issue, date(2026, 2, 5), date(2026, 2, 10)))   # in past

    def test_retest_and_next_course(self):
        self.assertEqual(proposed_retest_date(date(2026, 5, 1)), date(2026, 5, 8))
        self.assertEqual(next_course_suggestion("TW"), "Car Learner")
        self.assertEqual(next_course_suggestion("CL"), "Refresher")
        self.assertEqual(next_course_suggestion("CLL"), "Refresher")
        self.assertIsNone(next_course_suggestion("RF"))

    def test_compute_auto_stage(self):
        issue = date(2026, 1, 1)
        self.assertIsNone(compute_auto_stage("ll_issued", issue, date(2026, 1, 20)))
        self.assertEqual(compute_auto_stage("ll_issued", issue, date(2026, 1, 31)), "test_eligible")
        self.assertEqual(compute_auto_stage("test_eligible", issue, date(2026, 7, 2)), "ll_expired")


if __name__ == "__main__":
    unittest.main()
