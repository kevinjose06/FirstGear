"""Unit tests for fleet pure logic (Dev 2)."""

from datetime import datetime
import importlib.util
from pathlib import Path
import unittest

BACKEND_DIR = Path(__file__).resolve().parents[1]
_LOGIC_PATH = BACKEND_DIR / "app" / "modules" / "fleet" / "logic.py"
_spec = importlib.util.spec_from_file_location("fleet_logic", _LOGIC_PATH)
_fleet_logic = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fleet_logic)
find_lesson_for_offence = _fleet_logic.find_lesson_for_offence


def dt(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 14, hour, minute)


class TestFindLessonForOffence(unittest.TestCase):
    def setUp(self):
        self.lessons = [
            {
                "id": 101,
                "instructor_id": 5,
                "learner_id": 12,
                "block_start_at": dt(7, 30),  # 15m pickup buffer before 07:45
                "end_at": dt(8, 30),
                "status": "completed",
            },
            {
                "id": 102,
                "instructor_id": 6,
                "learner_id": 14,
                "block_start_at": dt(9, 0),
                "end_at": dt(9, 45),
                "status": "cancelled",
            },
        ]

    def test_matches_inside_lesson_window(self):
        match = find_lesson_for_offence(self.lessons, dt(8, 12))
        self.assertIsNotNone(match)
        self.assertEqual(match["id"], 101)
        self.assertEqual(match["instructor_id"], 5)
        self.assertEqual(match["learner_id"], 12)

    def test_matches_during_pickup_buffer(self):
        match = find_lesson_for_offence(self.lessons, dt(7, 35))
        self.assertIsNotNone(match)
        self.assertEqual(match["id"], 101)

    def test_ignores_cancelled_lesson(self):
        match = find_lesson_for_offence(self.lessons, dt(9, 15))
        self.assertIsNone(match)

    def test_returns_none_when_unscheduled(self):
        match = find_lesson_for_offence(self.lessons, dt(23, 15))
        self.assertIsNone(match)


if __name__ == "__main__":
    unittest.main()
