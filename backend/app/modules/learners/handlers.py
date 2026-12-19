from app.core.db import SessionLocal
from app.core.events import on
from app.modules.learners.models import Enrollment, Learner, TimelineEvent

def _add_timeline(learner_id: int, kind: str, title: str, detail: str | None = None, ref_type: str | None = None, ref_id: int | None = None):
    with SessionLocal() as db:
        db.add(TimelineEvent(
            learner_id=learner_id,
            kind=kind,
            title=title,
            detail=detail,
            ref_type=ref_type,
            ref_id=ref_id,
        ))
        db.commit()

@on("enrollment.created")
def on_enrollment_created(enrollment_id: int, learner_id: int, course_id: int, **_):
    _add_timeline(learner_id, "enrollment.created", "Enrolled in course", f"Course ID {course_id}", "enrollment", enrollment_id)

@on("lesson.booked")
def on_lesson_booked(lesson_id: int, learner_id: int, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if learner and learner.status not in ("enrolled", "active", "completed"):
            learner.status = "trial"
        db.add(TimelineEvent(learner_id=learner_id, kind="lesson.booked", title="Lesson booked", ref_type="lesson", ref_id=lesson_id))
        db.commit()

@on("lesson.moved")
def on_lesson_moved(lesson_id: int, learner_id: int, reason: str = "", **_):
    _add_timeline(learner_id, "lesson.moved", "Lesson rescheduled", reason or None, "lesson", lesson_id)

@on("lesson.cancelled")
def on_lesson_cancelled(lesson_id: int, learner_id: int, enrollment_id: int | None = None, late: bool = False, is_extra: bool = False, reason: str = "", **_):
    with SessionLocal() as db:
        if late and not is_extra and enrollment_id:
            enr = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
            if enr:
                enr.lessons_used += 1
                if enr.lessons_total > 0 and enr.lessons_used >= enr.lessons_total:
                    enr.status = "completed"
        detail = f"Late cancel counted: {late}. {reason}".strip()
        db.add(TimelineEvent(learner_id=learner_id, kind="lesson.cancelled", title="Lesson cancelled", detail=detail, ref_type="lesson", ref_id=lesson_id))
        db.commit()

@on("lesson.completed")
def on_lesson_completed(lesson_id: int, learner_id: int, enrollment_id: int | None = None, is_extra: bool = False, kind: str = "regular", **_):
    with SessionLocal() as db:
        if not is_extra and enrollment_id:
            enr = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
            if enr:
                enr.lessons_used += 1
                if enr.lessons_total > 0 and enr.lessons_used >= enr.lessons_total:
                    enr.status = "completed"
        db.add(TimelineEvent(learner_id=learner_id, kind="lesson.completed", title=f"Lesson completed ({kind})", ref_type="lesson", ref_id=lesson_id))
        db.commit()

@on("note.submitted")
def on_note_submitted(note_id: int, lesson_id: int, learner_id: int, **_):
    _add_timeline(learner_id, "note.submitted", "Instructor submitted lesson notes", f"Lesson #{lesson_id}", "lesson_note", note_id)

@on("licence.stage_changed")
def on_licence_stage(case_id: int, learner_id: int, stage: str, **_):
    _add_timeline(learner_id, "licence.stage_changed", f"Licence stage: {stage}", None, "licence_case", case_id)

@on("licence.expiring")
def on_licence_expiring(case_id: int, learner_id: int, days_left: int, **_):
    _add_timeline(learner_id, "licence.expiring", f"LL expiring in {days_left} days", None, "licence_case", case_id)

@on("licence.test_eligible")
def on_licence_eligible(case_id: int, learner_id: int, **_):
    _add_timeline(learner_id, "licence.test_eligible", "Eligible for RTO driving test", None, "licence_case", case_id)

@on("licence.test_booked")
def on_licence_booked(case_id: int, learner_id: int, date: str = "", **_):
    _add_timeline(learner_id, "licence.test_booked", f"RTO test booked ({date})", None, "licence_case", case_id)

@on("licence.test_result")
def on_licence_result(case_id: int, learner_id: int, result: str, attempt_no: int = 1, **_):
    with SessionLocal() as db:
        if result == "pass":
            learner = db.query(Learner).filter(Learner.id == learner_id).first()
            if learner:
                learner.status = "completed"
        db.add(TimelineEvent(
            learner_id=learner_id,
            kind="licence.test_result",
            title=f"RTO test {result} (attempt #{attempt_no})",
            ref_type="licence_case",
            ref_id=case_id,
        ))
        db.commit()

@on("invoice.issued")
def on_invoice_issued(invoice_id: int, learner_id: int, **_):
    _add_timeline(learner_id, "invoice.issued", "Invoice issued", None, "invoice", invoice_id)

@on("payment.received")
def on_payment_received(invoice_id: int, payment_id: int, learner_id: int, **_):
    _add_timeline(learner_id, "payment.received", "Payment received", None, "payment", payment_id)

@on("payment.due_soon")
def on_payment_due(plan_id: int, learner_id: int, **_):
    _add_timeline(learner_id, "payment.due_soon", "Installment due before test", None, "payment_plan", plan_id)
