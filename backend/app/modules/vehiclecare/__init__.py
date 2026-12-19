"""Vehicle care module registration, models, and scheduled checks."""

from app.core.db import SessionLocal

from . import handlers, models, service  # noqa: F401
from .router import router


def _scheduled_vehicle_check():
    with SessionLocal() as db:
        service.run_expiry_checks(db)


try:
    from app.core.scheduler import scheduler

    scheduler.add_job(_scheduled_vehicle_check, "interval", minutes=15, id="vehiclecare_expiry_checks", replace_existing=True)
except Exception:
    pass
