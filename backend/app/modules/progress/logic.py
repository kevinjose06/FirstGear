"""Pure business logic for progress and practice tests (no database dependencies)."""

from .config import (
    DRIVING_READY_MIN_LESSONS,
    DRIVING_READY_MIN_RATING,
    LL_READY_CONSECUTIVE_ATTEMPTS,
    LL_READY_THRESHOLD_PCT,
    PRACTICE_PASS_MARK_PCT,
)


def score(correct: int, total: int) -> int:
    """Return integer percentage score rounded to nearest whole number."""
    if total <= 0:
        return 0
    return round((correct / total) * 100)


def passed_practice(score_pct: int, pass_mark: int = PRACTICE_PASS_MARK_PCT) -> bool:
    """Return True when the practice test score meets or exceeds the pass mark."""
    return score_pct >= pass_mark


def ready_for_ll(
    last_scores: list[int],
    threshold: int = LL_READY_THRESHOLD_PCT,
    attempts_needed: int = LL_READY_CONSECUTIVE_ATTEMPTS,
) -> bool:
    """Return True if the last `attempts_needed` practice scores are all >= threshold."""
    if len(last_scores) < attempts_needed:
        return False
    return all(s >= threshold for s in last_scores[-attempts_needed:])


def latest_ratings(notes: list[dict]) -> dict[int, int]:
    """Merge ratings from notes sorted oldest-to-newest into {skill_id: latest_rating}."""
    merged: dict[int, int] = {}
    for note in notes:
        for skill_id, rating in (note.get("ratings") or {}).items():
            merged[int(skill_id)] = int(rating)
    return merged


def last_n_ratings(notes: list[dict], n: int = 3) -> dict[int, list[int]]:
    """Return up to the last `n` ratings per skill from notes sorted oldest-to-newest."""
    history: dict[int, list[int]] = {}
    for note in notes:
        for skill_id, rating in (note.get("ratings") or {}).items():
            sid = int(skill_id)
            history.setdefault(sid, []).append(int(rating))
    return {sid: vals[-n:] for sid, vals in history.items()}


def skill_trend(ratings_list: list[int]) -> str:
    """Return 'up', 'down', or 'flat' based on the last two ratings."""
    if len(ratings_list) < 2:
        return "flat"
    if ratings_list[-1] > ratings_list[-2]:
        return "up"
    if ratings_list[-1] < ratings_list[-2]:
        return "down"
    return "flat"


def ready_for_driving(
    lessons_done: int,
    ratings: dict[int, int],
    critical_ids: list[int],
    ll_ok: bool,
    min_lessons: int = DRIVING_READY_MIN_LESSONS,
    min_rating: int = DRIVING_READY_MIN_RATING,
) -> bool:
    """Return True when LL is valid/eligible, min lessons are done, and all critical skills >= min_rating."""
    if not ll_ok or lessons_done < min_lessons:
        return False
    if not critical_ids:
        return False
    return all(ratings.get(int(sid), 0) >= min_rating for sid in critical_ids)
