from datetime import datetime, date, timezone
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.db import Base

def utcnow() -> datetime:
    return datetime.now(timezone.utc)

class Course(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)  # TW, CL, CLL, RF
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    price: Mapped[int] = mapped_column(Integer, nullable=False)  # INR rupees
    vehicle_kind: Mapped[str] = mapped_column(String(20), nullable=False)  # scooter / car
    lessons_total: Mapped[int] = mapped_column(Integer, nullable=False)
    lesson_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=45)
    per_lesson: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    includes_pickup: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    includes_licence_service: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sim_sessions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    theory_classes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

class Learner(Base):
    __tablename__ = "learners"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)  # FG-0001
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(120), nullable=True)
    dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(20), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    parent_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    parent_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    vehicle_interest: Mapped[str] = mapped_column(String(20), default="car", nullable=False)
    has_ll: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ll_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    ll_issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="walk_in", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="trial", nullable=False)  # trial/enrolled/active/completed/dropped
    pickup_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    pickup_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    preferred_instructor_gender: Mapped[str | None] = mapped_column(String(20), nullable=True)
    preferred_instructor_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

class Enrollment(Base):
    __tablename__ = "enrollments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learners.id"), index=True, nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pending_sign", nullable=False)  # pending_sign/active/completed/cancelled
    lessons_total: Mapped[int] = mapped_column(Integer, nullable=False)
    lessons_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extra_lessons_purchased: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extra_lesson_price: Mapped[int] = mapped_column(Integer, default=450, nullable=False)
    plan: Mapped[str] = mapped_column(String(20), default="full", nullable=False)  # full / half_half
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    signature_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

class Enquiry(Base):
    __tablename__ = "enquiries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    vehicle_interest: Mapped[str] = mapped_column(String(20), default="car", nullable=False)
    has_ll: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    preferred_time: Mapped[str | None] = mapped_column(String(60), nullable=True)
    area: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="call", nullable=False)  # call/walk_in/whatsapp/web
    status: Mapped[str] = mapped_column(String(30), default="new", nullable=False)  # new/contacted/trial_booked/converted/lost
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_to_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    next_followup_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    trial_lesson_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    trial_outcome: Mapped[str | None] = mapped_column(String(30), nullable=True)  # pending/completed/no_show/liked/not_interested
    lost_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    learner_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

class EnquiryFollowup(Base):
    __tablename__ = "enquiry_followups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    enquiry_id: Mapped[int] = mapped_column(ForeignKey("enquiries.id"), index=True, nullable=False)
    staff_name: Mapped[str] = mapped_column(String(120), default="Staff", nullable=False)
    channel: Mapped[str] = mapped_column(String(30), default="call", nullable=False)  # call/whatsapp/walk_in
    outcome: Mapped[str] = mapped_column(String(40), default="contacted", nullable=False)  # contacted/no_answer/callback/trial_booked/lost
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    next_followup_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

class LearnerDocument(Base):
    __tablename__ = "learner_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learners.id"), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)  # id_proof/address_proof/photo/ll_copy/signed_form
    file_path: Mapped[str] = mapped_column(String(255), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

class TimelineEvent(Base):
    __tablename__ = "timeline_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learners.id"), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    ref_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    ref_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
