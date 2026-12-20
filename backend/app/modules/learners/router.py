from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from app.core.db import get_db
from app.core.deps import require_roles
from app.modules.learners import service
from app.modules.learners.models import Enrollment
from app.modules.learners.schemas import (
    CourseOut,
    DocumentOut,
    EnquiryCreate,
    EnquiryFollowupCreate,
    EnquiryFollowupOut,
    EnquiryOut,
    EnquiryUpdate,
    EnrollmentCreate,
    EnrollmentOut,
    ExtraClassesRequest,
    LearnerCreate,
    LearnerOut,
    LearnerUpdate,
    TimelineEventOut,
)

router = APIRouter()

@router.post("/enquiries", response_model=EnquiryOut)
def create_enquiry(payload: EnquiryCreate, db: Session = Depends(get_db)):
    return service.create_enquiry(db, payload)

@router.get("/enquiries", response_model=list[EnquiryOut])
def list_enquiries(status: str | None = None, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner"))):
    return service.list_enquiries(db, status)

@router.patch("/enquiries/{enquiry_id}", response_model=EnquiryOut)
def update_enquiry(enquiry_id: int, payload: EnquiryUpdate, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner"))):
    return service.update_enquiry(db, enquiry_id, payload)

@router.post("/enquiries/{enquiry_id}/convert", response_model=LearnerOut)
def convert_enquiry(enquiry_id: int, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner"))):
    return service.convert_enquiry(db, enquiry_id)

@router.get("/enquiries/{enquiry_id}/followups", response_model=list[EnquiryFollowupOut])
def list_followups(enquiry_id: int, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner"))):
    return service.list_followups(db, enquiry_id)

@router.post("/enquiries/{enquiry_id}/followups", response_model=EnquiryFollowupOut)
def add_followup(enquiry_id: int, payload: EnquiryFollowupCreate, db: Session = Depends(get_db), user=Depends(require_roles("staff", "owner"))):
    return service.add_followup(db, enquiry_id, payload, staff_name=user.name)

@router.get("/learners/search", response_model=list[LearnerOut])
def search_learners(q: str = "", db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner", "instructor"))):
    return service.search_learners(db, q)

@router.post("/learners", response_model=LearnerOut)
def create_learner(payload: LearnerCreate, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner"))):
    return service.create_learner(db, payload)

@router.get("/learners/{learner_id}", response_model=LearnerOut)
def get_learner(learner_id: int, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner", "instructor", "learner", "parent"))):
    learner = service.get_learner(db, learner_id)
    if not learner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learner not found")
    return learner

@router.patch("/learners/{learner_id}", response_model=LearnerOut)
def update_learner(learner_id: int, payload: LearnerUpdate, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner"))):
    return service.update_learner(db, learner_id, payload)

@router.get("/learners/{learner_id}/timeline", response_model=list[TimelineEventOut])
def get_timeline(learner_id: int, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner", "learner", "parent"))):
    return service.list_timeline(db, learner_id)

@router.post("/learners/{learner_id}/documents", response_model=DocumentOut)
def upload_document(
    learner_id: int,
    kind: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _=Depends(require_roles("staff", "owner", "learner")),
):
    return service.upload_document(db, learner_id, kind, file)

@router.get("/learners/{learner_id}/documents")
def list_documents(learner_id: int, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner", "learner", "parent"))):
    res = service.list_documents(db, learner_id)
    return {
        "documents": [DocumentOut.model_validate(d) for d in res["documents"]],
        "checklist": res["checklist"],
    }

@router.patch("/documents/{doc_id}/verify", response_model=DocumentOut)
def verify_document(doc_id: int, verified: bool = True, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner"))):
    return service.verify_document(db, doc_id, verified)

@router.get("/courses", response_model=list[CourseOut])
def list_courses(db: Session = Depends(get_db)):
    return service.list_courses(db)

@router.get("/enrollments", response_model=list[EnrollmentOut])
def list_enrollments(learner_id: int | None = None, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner", "learner", "parent"))):
    q = db.query(Enrollment)
    if learner_id is not None:
        q = q.filter(Enrollment.learner_id == learner_id)
    return q.order_by(Enrollment.id.desc()).all()

@router.post("/enrollments", response_model=EnrollmentOut)
def create_enrollment(payload: EnrollmentCreate, db: Session = Depends(get_db), user=Depends(require_roles("staff", "owner", "learner", "parent"))):
    if user.role in ("learner", "parent") and payload.learner_id != user.learner_id:
        raise HTTPException(status_code=403, detail="Cannot enroll another learner")
    return service.create_enrollment(db, payload)

@router.get("/enrollments/{enrollment_id}", response_model=EnrollmentOut)
def get_enrollment(enrollment_id: int, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner", "learner", "parent"))):
    enr = service.get_enrollment(db, enrollment_id)
    if not enr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")
    return enr

@router.get("/enrollments/{enrollment_id}/form")
def get_enrollment_form(enrollment_id: int, db: Session = Depends(get_db)):
    return service.get_enrollment_form(db, enrollment_id)

@router.post("/enrollments/{enrollment_id}/sign", response_model=EnrollmentOut)
def sign_enrollment(enrollment_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    return service.sign_enrollment(db, enrollment_id, file)

@router.post("/enrollments/{enrollment_id}/request-change")
def request_course_change(
    enrollment_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    user=Depends(require_roles("learner", "parent", "staff", "owner")),
):
    enr = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
    if not enr:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    if user.role in ("learner", "parent") and enr.learner_id != user.learner_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    if enr.lessons_used > 0:
        raise HTTPException(status_code=400, detail="Course change is not allowed after attending at least one lesson")
    target_course_id = payload.get("target_course_id")
    reason = payload.get("reason") or ""
    from app.modules.learners.models import Course, TimelineEvent
    target = db.query(Course).filter(Course.id == target_course_id).first()
    target_name = target.name if target else f"Course #{target_course_id}"
    db.add(
        TimelineEvent(
            learner_id=enr.learner_id,
            kind="course.change_requested",
            title=f"Course change requested: {target_name}",
            detail=reason or None,
        )
    )
    db.commit()
    return {"ok": True, "target_course": target_name}

@router.post("/enrollments/{enrollment_id}/extra-classes", response_model=EnrollmentOut)
def add_extra_classes(enrollment_id: int, payload: ExtraClassesRequest, db: Session = Depends(get_db), user=Depends(require_roles("staff", "owner"))):
    return service.add_extra_classes(db, enrollment_id, payload, actor=user)

@router.get("/learners/{learner_id}/workflow")
def get_learner_workflow(learner_id: int, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner", "learner", "parent"))):
    return service.get_learner_workflow(db, learner_id)
