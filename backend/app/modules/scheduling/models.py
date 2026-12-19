"""SQLAlchemy models owned by the scheduling module (PRD Section 4.1)."""

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)

from app.core.db import Base


class Lesson(Base):
    """Core table: scheduled, completed, cancelled, or no-show lessons."""

    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    learner_id = Column(Integer, ForeignKey("learners.id"), nullable=False, index=True)
    enrollment_id = Column(Integer, ForeignKey("enrollments.id"), nullable=True, index=True)
    instructor_id = Column(Integer, ForeignKey("instructors.id"), nullable=False, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)

    kind = Column(String(20), nullable=False)  # trial/regular/refresher/rto_test
    start_at = Column(DateTime, nullable=False, index=True)
    end_at = Column(DateTime, nullable=False, index=True)
    duration_min = Column(Integer, nullable=False)
    block_start_at = Column(DateTime, nullable=False, index=True)  # start minus pick-up buffer

    # booked/completed/cancelled/cancelled_late/no_show
    status = Column(String(20), nullable=False, default="booked", index=True)
    is_extra = Column(Boolean, nullable=False, default=False)
    pickup = Column(Boolean, nullable=False, default=False)
    pickup_address = Column(Text, nullable=True)
    lesson_no = Column(Integer, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    cancel_reason = Column(Text, nullable=True)
