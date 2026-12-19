"""Unit tests for vehiclecare pure logic."""

import importlib.util
import sys
import types
import unittest
from datetime import date
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

try:
    from app.modules.vehiclecare.logic import (
        days_until_expiry,
        doc_alert_level,
        is_service_due,
        summarize_vehicle_costs,
    )
except ModuleNotFoundError:
    pkg = "app.modules.vehiclecare"
    for name in ("app", "app.modules", pkg):
        sys.modules.setdefault(name, types.ModuleType(name))
    for sub in ("config", "logic"):
        spec = importlib.util.spec_from_file_location(f"{pkg}.{sub}", BACKEND / f"app/modules/vehiclecare/{sub}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[f"{pkg}.{sub}"] = mod
        spec.loader.exec_module(mod)
    from app.modules.vehiclecare.logic import (
        days_until_expiry,
        doc_alert_level,
        is_service_due,
        summarize_vehicle_costs,
    )


class TestVehicleCareLogic(unittest.TestCase):
    def test_expiry_and_alert_level(self):
        today = date(2026, 5, 1)
        self.assertEqual(days_until_expiry(date(2026, 5, 8), today), 7)
        self.assertEqual(doc_alert_level(7), "red")
        self.assertEqual(doc_alert_level(15), "amber")
        self.assertEqual(doc_alert_level(45), "ok")

    def test_is_service_due(self):
        today = date(2026, 5, 1)
        self.assertTrue(is_service_due(today, 10000, date(2026, 5, 6), None))
        self.assertFalse(is_service_due(today, 10000, date(2026, 5, 20), 12000))
        self.assertTrue(is_service_due(today, 11600, date(2026, 6, 1), 12000))

    def test_summarize_vehicle_costs(self):
        summary = summarize_vehicle_costs(
            services=[{"cost": 3500}, {"cost": 1200}],
            fuel_logs=[{"amount": 2000}, {"amount": 1500}],
            documents=[{"cost": 4500}],
        )
        self.assertEqual(
            summary,
            {"service_cost": 4700, "fuel_cost": 3500, "document_cost": 4500, "total_cost": 12700},
        )


if __name__ == "__main__":
    unittest.main()
