"""Event handlers and APScheduler jobs for the scheduling module."""

from datetime import date

from app.core.db import SessionLocal
from app.core.events import on

from . import service
from .config import REMINDER_INTERVAL_MINUTES


@on("vehicle.breakdown")
def on_vehicle_breakdown(vehicle_id: int, breakdown_id: int = None, issue: str = "", **_kwargs):
    """Automatically replan booked lessons for a broken-down vehicle."""
    with SessionLocal() as db:
        service.replan_for_vehicle(
            db,
            vehicle_id=vehicle_id,
            date_from=date.today(),
            reason="vehicle",
        )


@on("vehicle.downtime")
def on_vehicle_downtime(vehicle_id: int, date_from: str, date_to: str, reason: str = "garage", **_kwargs):
    """Automatically replan booked lessons overlapping vehicle downtime."""
    d_from = date.fromisoformat(date_from)
    d_to = date.fromisoformat(date_to)
    with SessionLocal() as db:
        service.replan_for_vehicle(
            db,
            vehicle_id=vehicle_id,
            date_from=d_from,
            date_to=d_to,
            reason="vehicle",
        )


@on("instructor.unavailable")
def on_instructor_unavailable(instructor_id: int, date_from: str, date_to: str, reason: str = "leave", **_kwargs):
    """Automatically replan booked lessons for an unavailable instructor."""
    d_from = date.fromisoformat(date_from)
    d_to = date.fromisoformat(date_to)
    with SessionLocal() as db:
        service.replan_for_instructor(
            db,
            instructor_id=instructor_id,
            date_from=d_from,
            date_to=d_to,
            reason="instructor",
        )


def _run_reminders_job():
    with SessionLocal() as db:
        service.run_reminders(db)


try:
    from app.core.scheduler import scheduler

    scheduler.add_job(
        _run_reminders_job,
        "interval",
        minutes=REMINDER_INTERVAL_MINUTES,
        id="scheduling_lesson_reminders",
        replace_existing=True,
    )
except Exception:
    # Safe no-op if core.scheduler is not yet present or APScheduler isn't running
    pass
