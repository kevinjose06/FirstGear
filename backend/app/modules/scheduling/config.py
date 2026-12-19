"""Scheduling configuration constants (PRD Section 1.6)."""

SLOT_GRID_MIN = 15
OPERATING_START_HOUR = 6   # 06:00
OPERATING_END_HOUR = 20    # 20:00

DURATION_MIN = {
    "scooter": 60,
    "car": 60,
    "refresher": 60,
    "trial": 30,
    "rto_test": 90,
}

# Instructor shifts as (start_hour, end_hour)
SHIFTS = {
    "morning": (6, 13),
    "evening": (13, 20),
    "full": (6, 20),
}

PICKUP_BUFFER_MIN = 15
MIN_PICKUP_BUFFER_MIN = 15
MAX_PICKUP_BUFFER_MIN = 45
PICKUP_AVG_SPEED_KMH = 20.0

LATE_CANCEL_HOURS = 3
DEFAULT_EXTRA_LESSON_PRICE = 450
MAX_LESSONS_PER_LEARNER_PER_DAY = 1
REMINDER_INTERVAL_MINUTES = 15

# Replanning window (±2 hours same day)
REPLAN_WINDOW_HOURS = 2
