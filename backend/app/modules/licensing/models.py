"""SQLAlchemy models owned by the licensing module."""

from datetime import date, datetime

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text

from app.core.db import Base


class LicenceCase(Base):
    __tablename__ = "licence_cases"

    id = Column(Integer, primary_key=True, index=True)
    learner_id = Column(Integer, ForeignKey("learners.id"), nullable=False, index=True)
    enrollment_id = Column(Integer, ForeignKey("enrollments.id"), nullable=True, index=True)
    stage = Column(String(40), nullable=False, default="documents_pending", index=True)
    ll_number = Column(String(64), nullable=True)
    ll_test_date = Column(Date, nullable=True)
    ll_issue_date = Column(Date, nullable=True)
    ll_expiry_date = Column(Date, nullable=True)
    earliest_test_date = Column(Date, nullable=True)
    rto_test_date = Column(Date, nullable=True)
    rto_test_slot = Column(String(32), nullable=True)
    test_vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    test_lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=True)
    attempt_no = Column(Integer, nullable=False, default=1)
    school_handles_paperwork = Column(Boolean, nullable=False, default=True)
    notes = Column(Text, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class TestAttempt(Base):
    __tablename__ = "test_attempts"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("licence_cases.id"), nullable=False, index=True)
    attempt_no = Column(Integer, nullable=False, default=1)
    test_date = Column(Date, nullable=False, default=date.today)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    result = Column(String(16), nullable=False)  # pass | fail
    remarks = Column(Text, nullable=True)


class LicenceFee(Base):
    __tablename__ = "licence_fees"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("licence_cases.id"), nullable=False, index=True)
    kind = Column(String(32), nullable=False)  # ll_fee | test_fee | licence_fee
    amount = Column(Integer, nullable=False)
    paid_on = Column(Date, nullable=False, default=date.today)
