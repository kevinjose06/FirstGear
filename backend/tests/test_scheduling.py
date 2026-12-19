"""Unit tests for scheduling pure logic (Dev 2)."""

from datetime import date, datetime, timedelta
import importlib.util
from pathlib import Path
import sys
import types
import unittest

# Load pure scheduling config + logic directly so tests run without SQLAlchemy installed
BACKEND_DIR = Path(__file__).resolve().parents[1]
_SCHED_DIR = BACKEND_DIR / "app" / "modules" / "scheduling"
_pkg = types.ModuleType("_sched_pure")
_pkg.__path__ = [str(_SCHED_DIR)]
sys.modules["_sched_pure"] = _pkg

_cfg_spec = importlib.util.spec_from_file_location("_sched_pure.config", _SCHED_DIR / "config.py")
_cfg_mod = importlib.util.module_from_spec(_cfg_spec)
sys.modules["_sched_pure.config"] = _cfg_mod
_cfg_spec.loader.exec_module(_cfg_mod)

_logic_spec = importlib.util.spec_from_file_location("_sched_pure.logic", _SCHED_DIR / "logic.py")
_logic_mod = importlib.util.module_from_spec(_logic_spec)
sys.modules["_sched_pure.logic"] = _logic_mod
_logic_spec.loader.exec_module(_logic_mod)

free_starts = _logic_mod.free_starts
is_late_cancel = _logic_mod.is_late_cancel
lesson_block = _logic_mod.lesson_block
overlaps = _logic_mod.overlaps
rank_pairs = _logic_mod.rank_pairs
shift_window = _logic_mod.shift_window
haversine_km = _logic_mod.haversine_km
distance_pickup_buffer_min = _logic_mod.distance_pickup_buffer_min
exceeds_daily_lesson_limit = _logic_mod.exceeds_daily_lesson_limit


def dt(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 20, hour, minute)


class TestOverlaps(unittest.TestCase):
    def test_overlapping_intervals(self):
        self.assertTrue(overlaps(dt(8, 0), dt(8, 45), dt(8, 30), dt(9, 15)))
        self.assertTrue(overlaps(dt(8, 0), dt(9, 0), dt(8, 15), dt(8, 45)))

    def test_touching_intervals_do_not_overlap(self):
        self.assertFalse(overlaps(dt(8, 0), dt(8, 45), dt(8, 45), dt(9, 30)))
        self.assertFalse(overlaps(dt(9, 30), dt(10, 15), dt(8, 45), dt(9, 30)))

    def test_disjoint_intervals(self):
        self.assertFalse(overlaps(dt(7, 0), dt(7, 45), dt(8, 0), dt(8, 45)))


class TestLateCancel(unittest.TestCase):
    def test_2h59_is_late(self):
        lesson_start = dt(10, 0)
        now = lesson_start - timedelta(hours=2, minutes=59)
        self.assertTrue(is_late_cancel(now, lesson_start))

    def test_exactly_3h00_is_not_late(self):
        lesson_start = dt(10, 0)
        now = lesson_start - timedelta(hours=3)
        self.assertFalse(is_late_cancel(now, lesson_start))

    def test_3h01_is_not_late(self):
        lesson_start = dt(10, 0)
        now = lesson_start - timedelta(hours=3, minutes=1)
        self.assertFalse(is_late_cancel(now, lesson_start))


class TestLessonBlock(unittest.TestCase):
    def test_without_pickup(self):
        b0, b1 = lesson_block(dt(8, 0), 45, pickup=False)
        self.assertEqual(b0, dt(8, 0))
        self.assertEqual(b1, dt(8, 45))

    def test_with_pickup_buffer(self):
        b0, b1 = lesson_block(dt(8, 0), 45, pickup=True, buffer_min=15)
        self.assertEqual(b0, dt(7, 45))
        self.assertEqual(b1, dt(8, 45))


class TestFreeStarts(unittest.TestCase):
    def test_all_free_in_two_hour_window(self):
        starts = free_starts(dt(8, 0), dt(10, 0), duration_min=45, busy=[], step_min=15)
        self.assertEqual(
            starts,
            [dt(8, 0), dt(8, 15), dt(8, 30), dt(8, 45), dt(9, 0), dt(9, 15)],
        )

    def test_respects_busy_interval(self):
        busy = [(dt(8, 30), dt(9, 15))]
        starts = free_starts(dt(8, 0), dt(10, 0), duration_min=45, busy=busy, step_min=15)
        self.assertNotIn(dt(8, 0), starts)  # ends 08:45, overlaps 08:30
        self.assertNotIn(dt(8, 30), starts)
        self.assertNotIn(dt(9, 0), starts)
        self.assertIn(dt(9, 15), starts)

    def test_pickup_buffer_blocks_previous_slot(self):
        busy = [(dt(8, 0), dt(8, 45))]
        starts_no_pickup = free_starts(dt(8, 0), dt(10, 0), duration_min=45, busy=busy, pickup=False)
        starts_pickup = free_starts(dt(8, 0), dt(10, 0), duration_min=45, busy=busy, pickup=True, buffer_min=15)
        self.assertIn(dt(8, 45), starts_no_pickup)
        self.assertNotIn(dt(8, 45), starts_pickup)  # pickup drive 08:30-08:45 overlaps busy
        self.assertIn(dt(9, 0), starts_pickup)

    def test_pickup_buffer_respects_day_start(self):
        starts = free_starts(dt(6, 0), dt(7, 0), duration_min=30, busy=[], pickup=True, buffer_min=15)
        self.assertNotIn(dt(6, 0), starts)  # pickup would start 05:45
        self.assertIn(dt(6, 15), starts)


class TestShiftWindowAndRanking(unittest.TestCase):
    def test_shift_windows(self):
        d = date(2026, 12, 20)
        self.assertEqual(shift_window(d, "morning"), (dt(6, 0), dt(13, 0)))
        self.assertEqual(shift_window(d, "evening"), (dt(13, 0), dt(20, 0)))
        self.assertEqual(shift_window(d, "full"), (dt(6, 0), dt(20, 0)))

    def test_rank_pairs_prefers_continuity_then_load(self):
        candidates = [
            {"instructor_id": 1, "vehicle_id": 10},
            {"instructor_id": 2, "vehicle_id": 11},
            {"instructor_id": 2, "vehicle_id": 12},
            {"instructor_id": 3, "vehicle_id": 10},
        ]
        ranked = rank_pairs(
            candidates,
            usual_instructor_id=2,
            last_vehicle_id=12,
            instructor_loads={1: 5, 2: 4, 3: 1},
        )
        self.assertEqual(ranked[0], {"instructor_id": 2, "vehicle_id": 12})
        self.assertEqual(ranked[1], {"instructor_id": 2, "vehicle_id": 11})
        # Between 1 and 3, neither is usual; 3 has last_vehicle_id? No (10 != 12), so least loaded wins
        self.assertEqual(ranked[2], {"instructor_id": 3, "vehicle_id": 10})
        self.assertEqual(ranked[3], {"instructor_id": 1, "vehicle_id": 10})


class TestDistanceBufferAndDailyLimit(unittest.TestCase):
    def test_haversine_pune_coords(self):
        # Shivajinagar to Kothrud in Pune is ~5 km
        km = haversine_km(18.5308, 73.8475, 18.5074, 73.8077)
        self.assertTrue(4.0 < km < 6.5)

    def test_distance_buffer_clamps_and_rounds_to_grid(self):
        # Missing coords -> default 15 min
        self.assertEqual(distance_pickup_buffer_min(None, None, 18.5, 73.8), 15)
        # Very close -> minimum 15 min
        self.assertEqual(distance_pickup_buffer_min(18.5204, 73.8567, 18.5210, 73.8570), 15)
        # ~5 km at 20 km/h = 15 min; ~8 km at 20 km/h = 24 min -> rounds up to 30 min
        self.assertEqual(distance_pickup_buffer_min(18.5308, 73.8475, 18.5074, 73.8077), 15)
        self.assertEqual(distance_pickup_buffer_min(18.5600, 73.7800, 18.5000, 73.8600), 45)

    def test_exceeds_daily_lesson_limit(self):
        d = date(2026, 12, 20)
        self.assertFalse(exceeds_daily_lesson_limit([], d))
        self.assertFalse(exceeds_daily_lesson_limit([datetime(2026, 12, 19, 8, 0)], d))
        self.assertTrue(exceeds_daily_lesson_limit([datetime(2026, 12, 20, 8, 0)], d))


if __name__ == "__main__":
    unittest.main()
