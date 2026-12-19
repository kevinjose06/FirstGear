from sqlalchemy import text
from app.core.db import SessionLocal
from app.core.events import on
from app.modules.learners.models import Course, Enquiry, Learner
from app.modules.messaging.service import notify

def _safe_row(db, sql: str, **params) -> dict | None:
    try:
        row = db.execute(text(sql), params).mappings().first()
        return dict(row) if row else None
    except Exception:
        return None

@on("enquiry.created")
def on_enquiry_created(enquiry_id: int, **_):
    with SessionLocal() as db:
        enq = db.query(Enquiry).filter(Enquiry.id == enquiry_id).first()
        if not enq:
            return
        notify(db, target="learner", phone=enq.phone, template_key="enquiry_received", name=enq.name)

@on("enrollment.created")
def on_enrollment_created(enrollment_id: int, learner_id: int, course_id: int, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        course = db.query(Course).filter(Course.id == course_id).first()
        if not learner or not course:
            return
        form_link = f"/enrollments/{enrollment_id}/sign"
        notify(
            db,
            learner_id=learner_id,
            target="learner",
            template_key="welcome",
            name=learner.name,
            course=course.name,
            lessons=course.lessons_total,
            form_link=form_link,
        )
        if learner.parent_phone:
            notify(
                db,
                learner_id=learner_id,
                target="parent",
                template_key="welcome",
                name=learner.name,
                course=course.name,
                lessons=course.lessons_total,
                form_link=form_link,
            )

@on("lesson.booked")
def on_lesson_booked(lesson_id: int, learner_id: int, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if not learner:
            return
        lesson = _safe_row(db, "SELECT * FROM lessons WHERE id = :id", id=lesson_id)
        if not lesson:
            return
        inst = _safe_row(db, "SELECT name FROM instructors WHERE id = :id", id=lesson.get("instructor_id"))
        veh = _safe_row(db, "SELECT label FROM vehicles WHERE id = :id", id=lesson.get("vehicle_id"))
        start = str(lesson.get("start_at", ""))
        date_str = start[:10] if len(start) >= 10 else start
        time_str = start[11:16] if len(start) >= 16 else ""
        pickup = lesson.get("pickup_address") or ("Pick-up included" if lesson.get("pickup") else "At school")
        if lesson.get("kind") == "trial":
            notify(
                db,
                learner_id=learner_id,
                target="learner",
                template_key="trial_booked",
                name=learner.name,
                date=date_str,
                time=time_str,
                instructor=(inst or {}).get("name", "Instructor"),
                pickup=pickup,
            )
        else:
            notify(
                db,
                learner_id=learner_id,
                target="learner",
                template_key="lesson_booked",
                name=learner.name,
                date=date_str,
                time=time_str,
                instructor=(inst or {}).get("name", "Instructor"),
                vehicle=(veh or {}).get("label", "Vehicle"),
                pickup=pickup,
            )

@on("lesson.moved")
def on_lesson_moved(lesson_id: int, learner_id: int, reason: str = "schedule update", **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if not learner:
            return
        lesson = _safe_row(db, "SELECT * FROM lessons WHERE id = :id", id=lesson_id)
        inst = _safe_row(db, "SELECT name FROM instructors WHERE id = :id", id=(lesson or {}).get("instructor_id"))
        veh = _safe_row(db, "SELECT label FROM vehicles WHERE id = :id", id=(lesson or {}).get("vehicle_id"))
        start = str((lesson or {}).get("start_at", ""))
        notify(
            db,
            learner_id=learner_id,
            target="learner",
            template_key="lesson_moved",
            name=learner.name,
            reason=reason,
            new_date=start[:10] if len(start) >= 10 else "",
            new_time=start[11:16] if len(start) >= 16 else "",
            instructor=(inst or {}).get("name", "Instructor"),
            vehicle=(veh or {}).get("label", "Vehicle"),
            link="/my-lessons",
        )

@on("lesson.cancelled")
def on_lesson_cancelled(lesson_id: int, learner_id: int, late: bool = False, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if not learner:
            return
        counted = "Counted as 1 used lesson (late cancel)." if late else "No lesson was deducted."
        notify(db, learner_id=learner_id, target="learner", template_key="lesson_cancelled", name=learner.name, counted=counted)

@on("lesson.reminder_due")
def on_lesson_reminder(lesson_id: int, learner_id: int, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if not learner:
            return
        lesson = _safe_row(db, "SELECT * FROM lessons WHERE id = :id", id=lesson_id)
        inst = _safe_row(db, "SELECT name FROM instructors WHERE id = :id", id=(lesson or {}).get("instructor_id"))
        enr = _safe_row(db, "SELECT lessons_total, lessons_used FROM enrollments WHERE id = :id", id=(lesson or {}).get("enrollment_id"))
        rem = max(0, (enr["lessons_total"] - enr["lessons_used"])) if enr else 0
        start = str((lesson or {}).get("start_at", ""))
        notify(
            db,
            learner_id=learner_id,
            target="learner",
            template_key="lesson_reminder",
            name=learner.name,
            time=start[11:16] if len(start) >= 16 else "",
            instructor=(inst or {}).get("name", "Instructor"),
            remaining=rem,
        )

@on("note.submitted")
def on_note_submitted(note_id: int, lesson_id: int, learner_id: int, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if not learner:
            return
        note = _safe_row(db, "SELECT practised_text, comment FROM lesson_notes WHERE id = :id", id=note_id)
        lesson = _safe_row(db, "SELECT lesson_no FROM lessons WHERE id = :id", id=lesson_id)
        params = dict(
            name=learner.name,
            lesson_no=(lesson or {}).get("lesson_no", 1),
            practised=(note or {}).get("practised_text", "Driving practice"),
            comment=(note or {}).get("comment", "Good progress"),
        )
        notify(db, learner_id=learner_id, target="learner", template_key="progress_update", **params)
        if learner.parent_phone:
            notify(db, learner_id=learner_id, target="parent", template_key="progress_update", **params)

@on("learner.test_ready")
def on_test_ready(learner_id: int, test_kind: str = "driving", **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if learner:
            notify(db, learner_id=learner_id, target="staff", template_key="test_ready", severity="info", name=learner.name, test_kind=test_kind)

@on("licence.expiring")
def on_licence_expiring(case_id: int, learner_id: int, days_left: int, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if not learner:
            return
        case = _safe_row(db, "SELECT ll_expiry_date FROM licence_cases WHERE id = :id", id=case_id)
        exp = str((case or {}).get("ll_expiry_date", ""))
        notify(db, learner_id=learner_id, target="learner", template_key="ll_expiring", severity="warn", name=learner.name, days_left=days_left, date=exp)
        notify(db, learner_id=learner_id, target="staff", template_key="ll_expiring", severity="alert", name=learner.name, days_left=days_left, date=exp)

@on("licence.test_eligible")
def on_licence_eligible(case_id: int, learner_id: int, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if not learner:
            return
        case = _safe_row(db, "SELECT earliest_test_date FROM licence_cases WHERE id = :id", id=case_id)
        notify(db, learner_id=learner_id, target="learner", template_key="test_eligible", name=learner.name, date=str((case or {}).get("earliest_test_date", "today")))

@on("licence.test_booked")
def on_licence_test_booked(case_id: int, learner_id: int, date: str = "", vehicle_id: int | None = None, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if not learner:
            return
        case = _safe_row(db, "SELECT rto_test_slot FROM licence_cases WHERE id = :id", id=case_id)
        veh = _safe_row(db, "SELECT label FROM vehicles WHERE id = :id", id=vehicle_id) if vehicle_id else None
        notify(
            db,
            learner_id=learner_id,
            target="learner",
            template_key="test_booked",
            date=date,
            slot=(case or {}).get("rto_test_slot", "Morning"),
            vehicle=(veh or {}).get("label", "School Car"),
        )

@on("licence.test_result")
def on_licence_test_result(case_id: int, learner_id: int, result: str, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        if not learner:
            return
        if result == "pass":
            notify(db, learner_id=learner_id, target="learner", template_key="test_pass", name=learner.name, review_link="/review", next_course="Highway Refresher")
        else:
            notify(db, learner_id=learner_id, target="learner", template_key="test_fail", name=learner.name, retest_date="next available slot")

@on("vehicle.breakdown")
def on_vehicle_breakdown(vehicle_id: int, breakdown_id: int, **_):
    with SessionLocal() as db:
        veh = _safe_row(db, "SELECT label FROM vehicles WHERE id = :id", id=vehicle_id)
        bd = _safe_row(db, "SELECT description FROM breakdowns WHERE id = :id", id=breakdown_id)
        notify(
            db,
            target="staff",
            severity="alert",
            template_key="vehicle_breakdown",
            vehicle=(veh or {}).get("label", f"Vehicle #{vehicle_id}"),
            issue=(bd or {}).get("description", "Breakdown"),
            affected="Upcoming",
        )

@on("vehicle.document_expiring")
def on_vehicle_doc_expiring(vehicle_id: int, doc_id: int, days_left: int, **_):
    with SessionLocal() as db:
        veh = _safe_row(db, "SELECT label FROM vehicles WHERE id = :id", id=vehicle_id)
        doc = _safe_row(db, "SELECT kind FROM vehicle_documents WHERE id = :id", id=doc_id)
        params = dict(vehicle=(veh or {}).get("label", f"Vehicle #{vehicle_id}"), doc=(doc or {}).get("kind", "Document"), days_left=days_left)
        notify(db, target="staff", severity="warn", template_key="vehicle_document_expiring", **params)
        notify(db, target="owner", severity="warn", template_key="vehicle_document_expiring", **params)

@on("vehicle.service_due")
def on_vehicle_service_due(vehicle_id: int, kind: str = "Periodic", **_):
    with SessionLocal() as db:
        veh = _safe_row(db, "SELECT label FROM vehicles WHERE id = :id", id=vehicle_id)
        notify(db, target="staff", severity="warn", template_key="vehicle_service_due", vehicle=(veh or {}).get("label", f"Vehicle #{vehicle_id}"), kind=kind)

@on("fine.traced")
def on_fine_traced(fine_id: int, instructor_id: int | None = None, learner_id: int | None = None, **_):
    with SessionLocal() as db:
        fine = _safe_row(db, "SELECT challan_no, vehicle_id FROM fines WHERE id = :id", id=fine_id)
        veh = _safe_row(db, "SELECT label FROM vehicles WHERE id = :id", id=(fine or {}).get("vehicle_id"))
        inst = _safe_row(db, "SELECT name FROM instructors WHERE id = :id", id=instructor_id) if instructor_id else None
        lrn = db.query(Learner).filter(Learner.id == learner_id).first() if learner_id else None
        notify(
            db,
            learner_id=learner_id,
            target="owner",
            severity="alert",
            template_key="fine_traced",
            challan_no=(fine or {}).get("challan_no", f"#{fine_id}"),
            vehicle=(veh or {}).get("label", "Vehicle"),
            instructor=(inst or {}).get("name", "Unknown"),
            learner=lrn.name if lrn else "Unknown",
        )

@on("invoice.issued")
def on_invoice_issued(invoice_id: int, learner_id: int, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        inv = _safe_row(db, "SELECT number, total, paid_amount FROM invoices WHERE id = :id", id=invoice_id)
        if not learner or not inv:
            return
        bal = (inv.get("total") or 0) - (inv.get("paid_amount") or 0)
        notify(
            db,
            learner_id=learner_id,
            target="learner",
            template_key="invoice_issued",
            name=learner.name,
            invoice_no=inv.get("number", f"INV-{invoice_id}"),
            total=inv.get("total", 0),
            balance=bal,
            upi_link=f"/bills/{invoice_id}",
        )

@on("payment.received")
def on_payment_received(invoice_id: int, payment_id: int, learner_id: int, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        inv = _safe_row(db, "SELECT number FROM invoices WHERE id = :id", id=invoice_id)
        pay = _safe_row(db, "SELECT amount FROM payments WHERE id = :id", id=payment_id)
        if not learner:
            return
        notify(
            db,
            learner_id=learner_id,
            target="learner",
            template_key="payment_received",
            name=learner.name,
            amount=(pay or {}).get("amount", 0),
            invoice_no=(inv or {}).get("number", f"INV-{invoice_id}"),
        )

@on("payment.due_soon")
def on_payment_due_soon(plan_id: int, learner_id: int, **_):
    with SessionLocal() as db:
        learner = db.query(Learner).filter(Learner.id == learner_id).first()
        plan = _safe_row(db, "SELECT amount FROM payment_plans WHERE id = :id", id=plan_id)
        if learner:
            notify(db, learner_id=learner_id, target="learner", template_key="payment_due_before_test", name=learner.name, amount=(plan or {}).get("amount", 0))
