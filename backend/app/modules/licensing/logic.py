"""Pure business logic for licensing (no database dependencies)."""

import calendar
from datetime import date, timedelta

from .config import EXPIRABLE_STAGES, RETEST_WAIT_DAYS, VALID_MONTHS, WAIT_DAYS


def _add_months(d: date, months: int) -> date:
    """Add calendar months to a date, clamping to the target month's last day."""
    total_months = (d.year * 12 + (d.month - 1)) + months
    year = total_months // 12
    month = (total_months % 12) + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(d.day, last_day))


def earliest_test_date(ll_issue: date) -> date:
    """Return the earliest date a learner can take the driving test (LL issue + 30 days)."""
    return ll_issue + timedelta(days=WAIT_DAYS)


def ll_expiry(ll_issue: date) -> date:
    """Return the LL expiry date (LL issue + 6 months)."""
    return _add_months(ll_issue, VALID_MONTHS)


def days_left(expiry: date, today: date) -> int:
    """Return remaining days until expiry (negative if already expired)."""
    return (expiry - today).days


def alert_level(days: int) -> str:
    """Return 'red' for <= 7 days, 'amber' for <= 30 days, otherwise 'ok'."""
    if days <= 7:
        return "red"
    if days <= 30:
        return "amber"
    return "ok"


def can_book_test(ll_issue: date, test_date: date, today: date) -> bool:
    """Check whether a driving test date is within the valid LL window and not in the past."""
    return earliest_test_date(ll_issue) <= test_date <= ll_expiry(ll_issue) and test_date >= today


def proposed_retest_date(fail_date: date) -> date:
    """Return the earliest retest date after a failed attempt (fail_date + 7 days)."""
    return fail_date + timedelta(days=RETEST_WAIT_DAYS)


def next_course_suggestion(course_code: str | None) -> str | None:
    """Suggest the next course after passing a driving test."""
    if course_code == "TW":
        return "Car Learner"
    if course_code in ("CL", "CLL"):
        return "Refresher"
    return None


def compute_auto_stage(current_stage: str, ll_issue_date: date | None, today: date) -> str | None:
    """Return a new automatic stage if date rules trigger a transition, else None."""
    if ll_issue_date is None:
        return None
    expiry = ll_expiry(ll_issue_date)
    if current_stage in EXPIRABLE_STAGES and today > expiry:
        return "ll_expired"
    if current_stage == "ll_issued" and today >= earliest_test_date(ll_issue_date):
        return "test_eligible"
    return None
