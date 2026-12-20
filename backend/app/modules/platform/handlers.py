from app.core.db import SessionLocal
from app.core.events import on
from app.modules.platform.models import SlotWaitlist
from app.modules.platform.service import log_audit

def _record(action: str, entity_type: str, entity_id: int | None = None, **after):
    with SessionLocal() as db:
        log_audit(db, action=action, entity_type=entity_type, entity_id=entity_id, after=after)
        db.commit()

@on("enquiry.created")
def _audit_enquiry(enquiry_id: int, **_):
    _record("enquiry.created", "enquiry", enquiry_id)

@on("enrollment.created")
def _audit_enrollment(enrollment_id: int, learner_id: int, course_id: int, **_):
    _record("enrollment.created", "enrollment", enrollment_id, learner_id=learner_id, course_id=course_id)

@on("lesson.booked")
def _audit_lesson_booked(lesson_id: int, learner_id: int, **_):
    _record("lesson.booked", "lesson", lesson_id, learner_id=learner_id)

@on("lesson.moved")
def _audit_lesson_moved(lesson_id: int, learner_id: int, reason: str = "", **_):
    _record("lesson.moved", "lesson", lesson_id, learner_id=learner_id, reason=reason)

@on("lesson.cancelled")
def _audit_lesson_cancelled(lesson_id: int, learner_id: int, late: bool = False, **_):
    with SessionLocal() as db:
        log_audit(db, action="lesson.cancelled", entity_type="lesson", entity_id=lesson_id, after={"learner_id": learner_id, "late": late})
        # Auto-notify highest-priority waiting learner on cancellation
        next_waiting = (
            db.query(SlotWaitlist)
            .filter(SlotWaitlist.status == "waiting")
            .order_by(SlotWaitlist.priority_score.desc(), SlotWaitlist.created_at.asc())
            .first()
        )
        if next_waiting:
            next_waiting.status = "notified"
            log_audit(db, action="waitlist.auto_notified", entity_type="waitlist", entity_id=next_waiting.id, after={"learner_id": next_waiting.learner_id, "freed_lesson_id": lesson_id})
        db.commit()

@on("lesson.completed")
def _audit_lesson_completed(lesson_id: int, learner_id: int, is_extra: bool = False, **_):
    _record("lesson.completed", "lesson", lesson_id, learner_id=learner_id, is_extra=is_extra)

@on("vehicle.breakdown")
def _audit_breakdown(vehicle_id: int, breakdown_id: int, **_):
    _record("vehicle.breakdown", "vehicle", vehicle_id, breakdown_id=breakdown_id)

@on("payment.received")
def _audit_payment(invoice_id: int, payment_id: int, learner_id: int, **_):
    _record("payment.received", "payment", payment_id, invoice_id=invoice_id, learner_id=learner_id)

@on("licence.test_result")
def _audit_test(case_id: int, learner_id: int, result: str, **_):
    _record("licence.test_result", "licence_case", case_id, learner_id=learner_id, result=result)
