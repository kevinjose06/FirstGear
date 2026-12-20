from app.core.db import SessionLocal
from app.core.events import on
from app.modules.billing.service import add_charge_line, create_invoice_for_enrollment
from app.modules.learners.models import Enrollment

@on("enrollment.created")
def on_enrollment_created(enrollment_id: int, learner_id: int, course_id: int, **_):
    with SessionLocal() as db:
        create_invoice_for_enrollment(db, enrollment_id, learner_id, course_id)

@on("lesson.completed")
def on_lesson_completed(lesson_id: int, learner_id: int, enrollment_id: int | None = None, is_extra: bool = False, kind: str = "regular", **_):
    with SessionLocal() as db:
        if is_extra:
            enr = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first() if enrollment_id else None
            price = enr.extra_lesson_price if enr else 450
            add_charge_line(db, learner_id, "extra_lesson", f"Extra lesson #{lesson_id}", price, taxable=True)
        elif kind == "refresher":
            add_charge_line(db, learner_id, "refresher", f"Refresher lesson #{lesson_id}", 500, taxable=True)

@on("lesson.cancelled")
def on_lesson_cancelled(lesson_id: int, learner_id: int, late: bool = False, is_extra: bool = False, **_):
    if late and is_extra:
        with SessionLocal() as db:
            add_charge_line(db, learner_id, "extra_lesson", f"Late cancel extra lesson #{lesson_id}", 450, taxable=True)

@on("licence.fee_recorded")
def on_licence_fee(learner_id: int, kind: str = "govt_fee", amount: int = 500, **_):
    with SessionLocal() as db:
        add_charge_line(db, learner_id, "govt_fee", f"RTO Govt Fee ({kind})", amount, taxable=False)

@on("licence.test_result")
def on_test_result(learner_id: int, result: str, **_):
    if result == "fail":
        with SessionLocal() as db:
            add_charge_line(db, learner_id, "retest", "RTO Retest Fee", 500, taxable=True)
