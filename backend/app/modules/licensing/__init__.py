"""Licensing module registration, event handlers, and scheduled checks."""

from app.core.db import SessionLocal

from . import handlers, models, service  # noqa: F401
from .router import router


def _scheduled_licence_check():
    with SessionLocal() as db:
        service.run_daily_checks(db)


try:
    from app.core.scheduler import scheduler

    scheduler.add_job(_scheduled_licence_check, "interval", minutes=15, id="licensing_daily_checks", replace_existing=True)
except Exception:
    pass
