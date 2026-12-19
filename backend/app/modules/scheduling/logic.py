"""Pure scheduling logic (no DB dependencies). Fully unit-tested."""

from datetime import date, datetime, time, timedelta
import math
from typing import Iterable, List, Optional, Sequence, Tuple

from .config import (
    LATE_CANCEL_HOURS,
    MAX_LESSONS_PER_LEARNER_PER_DAY,
    MAX_PICKUP_BUFFER_MIN,
    MIN_PICKUP_BUFFER_MIN,
    OPERATING_END_HOUR,
    OPERATING_START_HOUR,
    PICKUP_AVG_SPEED_KMH,
    PICKUP_BUFFER_MIN,
    SHIFTS,
    SLOT_GRID_MIN,
)

Interval = Tuple[datetime, datetime]


def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    """Return True if half-open intervals [a_start, a_end) and [b_start, b_end) overlap."""
    return a_start < b_end and a_end > b_start


def is_late_cancel(now: datetime, lesson_start: datetime, hours: int = LATE_CANCEL_HOURS) -> bool:
    """Return True when cancellation happens strictly less than `hours` before start."""
    return (lesson_start - now) < timedelta(hours=hours)


def lesson_block(
    start: datetime,
    duration_min: int,
    pickup: bool,
    buffer_min: int = PICKUP_BUFFER_MIN,
) -> Interval:
    """Interval blocked for instructor and vehicle (includes the pick-up drive)."""
    block_start = start - timedelta(minutes=buffer_min) if pickup else start
    return block_start, start + timedelta(minutes=duration_min)


def free_starts(
    day_start: datetime,
    day_end: datetime,
    duration_min: int,
    busy: Sequence[Interval],
    step_min: int = SLOT_GRID_MIN,
    pickup: bool = False,
    buffer_min: int = PICKUP_BUFFER_MIN,
) -> List[datetime]:
    """Return candidate start times within [day_start, day_end] that avoid all busy intervals.

    `busy` is the combined list of (start, end) intervals already taken by
    ALL relevant resources (instructor, vehicle, learner).
    """
    out: List[datetime] = []
    t = day_start
    dur = timedelta(minutes=duration_min)
    step = timedelta(minutes=step_min)
    while t + dur <= day_end:
        b0, b1 = lesson_block(t, duration_min, pickup, buffer_min)
        if b0 >= day_start and not any(overlaps(b0, b1, s, e) for s, e in busy):
            out.append(t)
        t += step
    return out


def shift_window(day, shift: str) -> Interval:
    """Return (window_start, window_end) intersecting an instructor shift with operating hours."""
    s_start, s_end = SHIFTS.get(shift, SHIFTS["full"])
    start_h = max(s_start, OPERATING_START_HOUR)
    end_h = min(s_end, OPERATING_END_HOUR)
    tz = getattr(day, "tzinfo", None)
    d = day.date() if isinstance(day, datetime) else day
    w_start = datetime.combine(d, time(hour=start_h), tzinfo=tz)
    w_end = datetime.combine(d, time(hour=end_h), tzinfo=tz)
    return w_start, w_end


def rank_pairs(
    candidates: Iterable[dict],
    usual_instructor_id: Optional[int] = None,
    last_vehicle_id: Optional[int] = None,
    instructor_loads: Optional[dict] = None,
) -> List[dict]:
    """Rank (instructor, vehicle) option dicts for progress continuity and load balancing.

    Priority:
      1. Learner's usual instructor
      2. Car/scooter the learner used last
      3. Least-loaded instructor
      4. Deterministic tie-breaker on instructor_id, vehicle_id
    """
    loads = instructor_loads or {}

    def sort_key(c: dict):
        inst_id = c["instructor_id"]
        veh_id = c["vehicle_id"]
        return (
            0 if usual_instructor_id is not None and inst_id == usual_instructor_id else 1,
            0 if last_vehicle_id is not None and veh_id == last_vehicle_id else 1,
            loads.get(inst_id, 0),
            inst_id,
            veh_id,
        )

    return sorted(candidates, key=sort_key)


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometres between two (lat, lng) coordinates."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def distance_pickup_buffer_min(
    lat1: Optional[float],
    lng1: Optional[float],
    lat2: Optional[float],
    lng2: Optional[float],
    speed_kmh: float = PICKUP_AVG_SPEED_KMH,
    min_min: int = MIN_PICKUP_BUFFER_MIN,
    max_min: int = MAX_PICKUP_BUFFER_MIN,
    step_min: int = SLOT_GRID_MIN,
) -> int:
    """Compute a 15-min-grid pick-up drive buffer from two coordinates, clamped to [min_min, max_min]."""
    if None in (lat1, lng1, lat2, lng2):
        return min_min
    km = haversine_km(lat1, lng1, lat2, lng2)
    raw_min = (km / speed_kmh) * 60.0
    rounded = int(math.ceil(raw_min / step_min) * step_min)
    return max(min_min, min(max_min, rounded))


def exceeds_daily_lesson_limit(
    existing_starts: Iterable[datetime],
    target_date: date,
    max_per_day: int = MAX_LESSONS_PER_LEARNER_PER_DAY,
) -> bool:
    """Return True if the learner already has `max_per_day` lessons on `target_date`."""
    count = sum(1 for dt in existing_starts if dt.date() == target_date)
    return count >= max_per_day
