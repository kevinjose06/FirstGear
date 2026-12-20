from datetime import datetime, timezone
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import or_, text
from sqlalchemy.orm import Session
from app.core.events import publish
from app.core.storage import save_upload
from app.modules.learners.logic import compute_doc_checklist, format_learner_code
from app.modules.learners.models import (
    Course,
    Enquiry,
    EnquiryFollowup,
    Enrollment,
    Learner,
    LearnerDocument,
    TimelineEvent,
)
from app.modules.learners.schemas import (
    EnquiryCreate,
    EnquiryFollowupCreate,
    EnquiryUpdate,
    EnrollmentCreate,
    ExtraClassesRequest,
    LearnerCreate,
    LearnerUpdate,
)

def _next_learner_code(db: Session) -> str:
    last = db.query(Learner).order_by(Learner.id.desc()).first()
    return format_learner_code((last.id if last else 0) + 1)

def get_learner(db: Session, learner_id: int) -> Learner | None:
    return db.query(Learner).filter(Learner.id == learner_id).first()

def get_enrollment(db: Session, enrollment_id: int) -> Enrollment | None:
    return db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()

def list_courses(db: Session) -> list[Course]:
    return db.query(Course).order_by(Course.id).all()

def create_enquiry(db: Session, data: EnquiryCreate) -> Enquiry:
    enq = Enquiry(**data.model_dump())
    db.add(enq)
    db.commit()
    db.refresh(enq)
    publish("enquiry.created", enquiry_id=enq.id)
    return enq

def list_enquiries(db: Session, status_filter: str | None = None) -> list[Enquiry]:
    q = db.query(Enquiry)
    if status_filter:
        q = q.filter(Enquiry.status == status_filter)
    return q.order_by(Enquiry.created_at.desc(), Enquiry.id.desc()).all()

def update_enquiry(db: Session, enquiry_id: int, data: EnquiryUpdate) -> Enquiry:
    enq = db.query(Enquiry).filter(Enquiry.id == enquiry_id).first()
    if not enq:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enquiry not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(enq, k, v)
    enq.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(enq)
    return enq

def list_followups(db: Session, enquiry_id: int) -> list[EnquiryFollowup]:
    return (
        db.query(EnquiryFollowup)
        .filter(EnquiryFollowup.enquiry_id == enquiry_id)
        .order_by(EnquiryFollowup.created_at.desc(), EnquiryFollowup.id.desc())
        .all()
    )

def add_followup(db: Session, enquiry_id: int, data: EnquiryFollowupCreate, staff_name: str = "Staff") -> EnquiryFollowup:
    enq = db.query(Enquiry).filter(Enquiry.id == enquiry_id).first()
    if not enq:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enquiry not found")
    f = EnquiryFollowup(
        enquiry_id=enquiry_id,
        staff_name=staff_name,
        channel=data.channel,
        outcome=data.outcome,
        notes=data.notes,
        next_followup_at=data.next_followup_at,
    )
    db.add(f)
    if data.next_followup_at:
        enq.next_followup_at = data.next_followup_at
    if data.new_status:
        enq.status = data.new_status
    elif enq.status == "new":
        enq.status = "contacted"
    enq.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(f)
    return f

def convert_enquiry(db: Session, enquiry_id: int) -> Learner:
    enq = db.query(Enquiry).filter(Enquiry.id == enquiry_id).first()
    if not enq:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enquiry not found")
    if enq.learner_id:
        existing = get_learner(db, enq.learner_id)
        if existing:
            return existing

    learner = Learner(
        code=_next_learner_code(db),
        name=enq.name,
        phone=enq.phone,
        vehicle_interest=enq.vehicle_interest,
        has_ll=enq.has_ll,
        source=enq.source,
        status="trial",
        pickup_address=enq.area,
    )
    db.add(learner)
    db.flush()
    enq.learner_id = learner.id
    enq.status = "converted"
    db.add(TimelineEvent(
        learner_id=learner.id,
        kind="enquiry.converted",
        title="Converted from enquiry",
        detail=f"Source: {enq.source}, interest: {enq.vehicle_interest}",
        ref_type="enquiry",
        ref_id=enq.id,
    ))
    db.commit()
    db.refresh(learner)
    return learner

def search_learners(db: Session, q: str = "") -> list[Learner]:
    query = db.query(Learner)
    if q.strip():
        pat = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Learner.name.ilike(pat),
                Learner.phone.ilike(pat),
                Learner.code.ilike(pat),
            )
        )
    return query.order_by(Learner.id.desc()).limit(50).all()

def create_learner(db: Session, data: LearnerCreate) -> Learner:
    learner = Learner(code=_next_learner_code(db), **data.model_dump())
    db.add(learner)
    db.commit()
    db.refresh(learner)
    return learner

def update_learner(db: Session, learner_id: int, data: LearnerUpdate) -> Learner:
    learner = get_learner(db, learner_id)
    if not learner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learner not found")
    updates = data.model_dump(exclude_unset=True)
    target_status = updates.get("status", learner.status)
    target_has_ll = updates.get("has_ll", learner.has_ll)
    if target_status in ("enrolled", "active", "completed") and not target_has_ll:
        has_ll_doc = (
            db.query(LearnerDocument)
            .filter(LearnerDocument.learner_id == learner.id, LearnerDocument.kind == "ll_copy")
            .first()
            is not None
        )
        if not has_ll_doc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot set status to enrolled/active/completed without a Learner's Licence (LL).",
            )
    for k, v in updates.items():
        setattr(learner, k, v)
    db.commit()
    db.refresh(learner)
    return learner

def upload_document(db: Session, learner_id: int, kind: str, file: UploadFile) -> LearnerDocument:
    learner = get_learner(db, learner_id)
    if not learner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learner not found")
    path = save_upload(file, f"learners/{learner_id}")
    doc = LearnerDocument(learner_id=learner_id, kind=kind, file_path=path)
    if kind == "ll_copy":
        learner.has_ll = True
        try:
            db.execute(
                text("UPDATE licence_cases SET stage = 'documents_collected' WHERE learner_id = :lid AND stage = 'documents_pending'"),
                {"lid": learner_id},
            )
        except Exception:
            pass
    db.add(doc)
    db.add(TimelineEvent(
        learner_id=learner_id,
        kind="document.uploaded",
        title=f"Document uploaded: {kind}",
        ref_type="learner_document",
    ))
    db.commit()
    db.refresh(doc)
    return doc

def list_documents(db: Session, learner_id: int) -> dict:
    docs = db.query(LearnerDocument).filter(LearnerDocument.learner_id == learner_id).order_by(LearnerDocument.uploaded_at.desc()).all()
    checklist = compute_doc_checklist({d.kind for d in docs})
    return {"documents": docs, "checklist": checklist}

def verify_document(db: Session, doc_id: int, verified: bool = True) -> LearnerDocument:
    doc = db.query(LearnerDocument).filter(LearnerDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    doc.verified = verified
    db.commit()
    db.refresh(doc)
    return doc

def create_enrollment(db: Session, data: EnrollmentCreate) -> Enrollment:
    learner = get_learner(db, data.learner_id)
    if not learner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learner not found")
    course = db.query(Course).filter(Course.id == data.course_id).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    has_ll_doc = (
        db.query(LearnerDocument)
        .filter(LearnerDocument.learner_id == learner.id, LearnerDocument.kind == "ll_copy")
        .first()
        is not None
    )
    if not learner.has_ll and not has_ll_doc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A Learner's Licence (LL) is required before enrolling. Please upload the LL document first.",
        )

    enr = Enrollment(
        learner_id=learner.id,
        course_id=course.id,
        status="pending_sign",
        lessons_total=course.lessons_total,
        lessons_used=0,
        plan=data.plan,
    )
    learner.status = "enrolled"
    db.add(enr)
    db.commit()
    db.refresh(enr)
    publish("enrollment.created", enrollment_id=enr.id, learner_id=learner.id, course_id=course.id)
    return enr

def get_enrollment_form(db: Session, enrollment_id: int) -> dict:
    enr = get_enrollment(db, enrollment_id)
    if not enr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")
    learner = get_learner(db, enr.learner_id)
    course = db.query(Course).filter(Course.id == enr.course_id).first()
    return {
        "enrollment_id": enr.id,
        "status": enr.status,
        "plan": enr.plan,
        "lessons_total": enr.lessons_total,
        "extra_lesson_price": enr.extra_lesson_price,
        "signed_at": enr.signed_at,
        "signature_path": enr.signature_path,
        "learner": {
            "id": learner.id,
            "code": learner.code,
            "name": learner.name,
            "phone": learner.phone,
            "address": learner.address,
        },
        "course": {
            "id": course.id,
            "code": course.code,
            "name": course.name,
            "price": course.price,
            "includes_pickup": course.includes_pickup,
            "includes_licence_service": course.includes_licence_service,
        },
        "terms": [
            "Free lesson reschedule/cancel up to 3 hours before start time.",
            "Late cancellations (<3 hours) count as 1 used lesson.",
            "Extra lessons beyond course limit are billed at ₹450/lesson.",
        ],
    }

def sign_enrollment(db: Session, enrollment_id: int, file: UploadFile) -> Enrollment:
    enr = get_enrollment(db, enrollment_id)
    if not enr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")
    path = save_upload(file, f"signatures/{enrollment_id}")
    enr.signature_path = path
    enr.signed_at = datetime.now(timezone.utc)
    enr.status = "active"
    learner = get_learner(db, enr.learner_id)
    if learner:
        learner.status = "active"
    db.add(LearnerDocument(learner_id=enr.learner_id, kind="signed_form", file_path=path, verified=True))
    db.add(TimelineEvent(
        learner_id=enr.learner_id,
        kind="enrollment.signed",
        title="Enrollment form signed",
        ref_type="enrollment",
        ref_id=enr.id,
    ))
    db.commit()
    db.refresh(enr)
    return enr

def list_timeline(db: Session, learner_id: int) -> list[TimelineEvent]:
    return (
        db.query(TimelineEvent)
        .filter(TimelineEvent.learner_id == learner_id)
        .order_by(TimelineEvent.at.desc(), TimelineEvent.id.desc())
        .all()
    )

def add_extra_classes(db: Session, enrollment_id: int, data: ExtraClassesRequest, actor=None) -> Enrollment:
    if data.count <= 0 or data.count > 20:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Count must be between 1 and 20")
    enr = get_enrollment(db, enrollment_id)
    if not enr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")

    enr.lessons_total += data.count
    enr.extra_lessons_purchased += data.count
    if enr.status == "completed":
        enr.status = "active"

    charge_amount = data.count * enr.extra_lesson_price
    desc = f"Additional {data.count} extra classes" + (f" ({data.reason})" if data.reason else "")
    db.add(TimelineEvent(
        learner_id=enr.learner_id,
        kind="enrollment.extra_classes",
        title=f"Added {data.count} extra classes (₹{charge_amount})",
        detail=data.reason,
        ref_type="enrollment",
        ref_id=enr.id,
    ))
    try:
        from app.modules.platform.service import log_audit
        log_audit(db, action="enrollment.extra_classes", entity_type="enrollment", entity_id=enr.id, actor=actor, after={"count": data.count, "amount": charge_amount, "reason": data.reason})
    except Exception:
        pass
    db.commit()
    db.refresh(enr)

    try:
        from app.modules.billing.service import add_charge_line
        add_charge_line(db, enr.learner_id, "extra_lesson", desc, charge_amount, taxable=True)
    except Exception:
        pass
    return enr

def get_learner_workflow(db: Session, learner_id: int) -> dict:
    learner = get_learner(db, learner_id)
    if not learner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learner not found")

    enq = db.query(Enquiry).filter(Enquiry.learner_id == learner_id).order_by(Enquiry.id.desc()).first()
    docs = list_documents(db, learner_id)
    enr = db.query(Enrollment).filter(Enrollment.learner_id == learner_id).order_by(Enrollment.id.desc()).first()

    lessons = []
    try:
        lessons = [dict(r) for r in db.execute(text("SELECT id, kind, status, start_at, is_extra FROM lessons WHERE learner_id = :id ORDER BY start_at DESC"), {"id": learner_id}).mappings().all()]
    except Exception:
        pass

    trial_lessons = [l for l in lessons if l["kind"] == "trial"]
    completed_lessons = [l for l in lessons if l["status"] == "completed"]

    licence_stage = None
    try:
        row = db.execute(text("SELECT stage FROM licence_cases WHERE learner_id = :id ORDER BY id DESC LIMIT 1"), {"id": learner_id}).mappings().first()
        if row:
            licence_stage = row["stage"]
    except Exception:
        pass

    outstanding = 0
    try:
        from app.modules.billing.service import outstanding_for_learner
        outstanding = outstanding_for_learner(db, learner_id)
    except Exception:
        pass

    return {
        "learner_id": learner_id,
        "status": learner.status,
        "enquiry": {"id": enq.id, "source": enq.source, "trial_outcome": enq.trial_outcome} if enq else None,
        "trial_count": len(trial_lessons),
        "docs_complete": docs["checklist"]["complete"],
        "docs_missing": docs["checklist"]["missing"],
        "enrollment": {
            "id": enr.id,
            "status": enr.status,
            "lessons_total": enr.lessons_total,
            "lessons_used": enr.lessons_used,
            "extra_lessons_purchased": enr.extra_lessons_purchased,
            "signed": bool(enr.signed_at),
        } if enr else None,
        "lessons_booked": len([l for l in lessons if l["status"] == "booked"]),
        "lessons_completed": len(completed_lessons),
        "licence_stage": licence_stage,
        "outstanding": outstanding,
    }
