"""Pure fleet logic (no DB dependencies)."""

from datetime import datetime
from typing import Iterable, Optional


def find_lesson_for_offence(lessons: Iterable[dict], offence_at: datetime) -> Optional[dict]:
    """Return the lesson whose [block_start_at, end_at] window contains `offence_at`.

    Prefers non-cancelled lessons (completed, booked, no_show). If multiple match
    (should never happen with conflict-free scheduling), picks the one with the
    latest `block_start_at`.
    """
    valid_statuses = {"booked", "completed", "no_show"}
    matches = [
        l for l in lessons
        if l.get("status") in valid_statuses
        and l["block_start_at"] <= offence_at <= l["end_at"]
    ]
    if not matches:
        return None
    matches.sort(key=lambda l: l["block_start_at"], reverse=True)
    return matches[0]
