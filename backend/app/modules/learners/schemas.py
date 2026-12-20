from datetime import datetime, date
from pydantic import BaseModel, ConfigDict

class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    price: int
    vehicle_kind: str
    lessons_total: int
    lesson_minutes: int
    per_lesson: bool
    includes_pickup: bool
    includes_licence_service: bool
    sim_sessions: int
    theory_classes: int

class EnquiryCreate(BaseModel):
    name: str
    phone: str
    vehicle_interest: str = "car"
    has_ll: bool = False
    preferred_time: str | None = None
    area: str | None = None
    source: str = "call"
    notes: str | None = None
    assigned_to_name: str | None = None
    next_followup_at: datetime | None = None

class EnquiryUpdate(BaseModel):
    status: str | None = None
    notes: str | None = None
    preferred_time: str | None = None
    area: str | None = None
    vehicle_interest: str | None = None
    has_ll: bool | None = None
    assigned_to_name: str | None = None
    next_followup_at: datetime | None = None
    trial_lesson_id: int | None = None
    trial_outcome: str | None = None
    lost_reason: str | None = None

class EnquiryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    phone: str
    vehicle_interest: str
    has_ll: bool
    preferred_time: str | None = None
    area: str | None = None
    source: str
    status: str
    notes: str | None = None
    assigned_to_name: str | None = None
    next_followup_at: datetime | None = None
    trial_lesson_id: int | None = None
    trial_outcome: str | None = None
    lost_reason: str | None = None
    created_at: datetime
    updated_at: datetime
    learner_id: int | None = None

class EnquiryFollowupCreate(BaseModel):
    channel: str = "call"
    outcome: str = "contacted"
    notes: str
    next_followup_at: datetime | None = None
    new_status: str | None = None

class EnquiryFollowupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    enquiry_id: int
    staff_name: str
    channel: str
    outcome: str
    notes: str
    next_followup_at: datetime | None = None
    created_at: datetime

class LearnerCreate(BaseModel):
    name: str
    phone: str
    email: str | None = None
    dob: date | None = None
    gender: str | None = None
    address: str | None = None
    parent_name: str | None = None
    parent_phone: str | None = None
    vehicle_interest: str = "car"
    has_ll: bool = False
    ll_number: str | None = None
    ll_issue_date: date | None = None
    source: str = "walk_in"
    pickup_required: bool = False
    pickup_address: str | None = None
    preferred_instructor_gender: str | None = None

class LearnerUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    dob: date | None = None
    gender: str | None = None
    address: str | None = None
    parent_name: str | None = None
    parent_phone: str | None = None
    vehicle_interest: str | None = None
    has_ll: bool | None = None
    ll_number: str | None = None
    ll_issue_date: date | None = None
    status: str | None = None
    pickup_required: bool | None = None
    pickup_address: str | None = None
    preferred_instructor_gender: str | None = None
    preferred_instructor_id: int | None = None

class LearnerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    phone: str
    email: str | None = None
    dob: date | None = None
    gender: str | None = None
    address: str | None = None
    parent_name: str | None = None
    parent_phone: str | None = None
    vehicle_interest: str
    has_ll: bool
    ll_number: str | None = None
    ll_issue_date: date | None = None
    source: str
    status: str
    pickup_required: bool
    pickup_address: str | None = None
    preferred_instructor_gender: str | None = None
    preferred_instructor_id: int | None = None
    created_at: datetime

class EnrollmentCreate(BaseModel):
    learner_id: int
    course_id: int
    plan: str = "full"

class EnrollmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    learner_id: int
    course_id: int
    status: str
    lessons_total: int
    lessons_used: int
    extra_lessons_purchased: int = 0
    extra_lesson_price: int
    plan: str
    signed_at: datetime | None = None
    signature_path: str | None = None
    joined_at: datetime

class ExtraClassesRequest(BaseModel):
    count: int = 2
    reason: str | None = None

class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    learner_id: int
    kind: str
    file_path: str
    uploaded_at: datetime
    verified: bool

class TimelineEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    learner_id: int
    kind: str
    title: str
    detail: str | None = None
    at: datetime
    ref_type: str | None = None
    ref_id: int | None = None
