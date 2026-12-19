"""Event subscribers for the licensing module."""

from sqlalchemy import text

from app.core.db import SessionLocal
from app.core.events import on

from . import service


@on("enrollment.created")
def on_enrollment_created(enrollment_id: int, learner_id: int, course_id: int | None = None, **_kwargs):
    with SessionLocal() as db:
        course_code = None
        has_ll = False
        ll_number = None
        ll_issue_date = None
        try:
            if course_id is not None:
                row = db.execute(text("SELECT code FROM courses WHERE id = :cid"), {"cid": course_id}).first()
                if row:
                    course_code = row[0]
            lrow = db.execute(
                text("SELECT has_ll, ll_number, ll_issue_date FROM learners WHERE id = :lid"),
                {"lid": learner_id},
            ).first()
            if lrow:
                has_ll = bool(lrow[0])
                ll_number = lrow[1]
                ll_issue_date = lrow[2]
        except Exception:
            pass

        service.open_case_for_enrollment(
            db,
            learner_id=learner_id,
            enrollment_id=enrollment_id,
            course_code=course_code,
            has_ll=has_ll,
            ll_number=ll_number,
            ll_issue_date=ll_issue_date,
        )
