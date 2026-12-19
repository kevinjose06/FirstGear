"""SQLAlchemy models owned by the fleet module (PRD Sections 4.1 & 4.2)."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)

from app.core.db import Base


def _utcnow():
    return datetime.now(timezone.utc)


class Instructor(Base):
    """Core table: driving instructors."""

    __tablename__ = "instructors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    phone = Column(String(20), nullable=False, unique=True, index=True)
    gender = Column(String(20), nullable=False, default="other")  # male/female/other
    shift = Column(String(20), nullable=False, default="full")  # morning/evening/full
    skills = Column(String(100), nullable=False, default="car")  # comma-separated: scooter,car
    hourly_pay = Column(Numeric(10, 2), nullable=False, default=250)
    active = Column(Boolean, nullable=False, default=True)


class Vehicle(Base):
    """Core table: dual-control cars and scooters."""

    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    label = Column(String(60), nullable=False, unique=True)  # e.g., "Car 7"
    reg_no = Column(String(30), nullable=False, unique=True)  # e.g., "MH12 AB 1234"
    kind = Column(String(20), nullable=False)  # car/scooter
    model = Column(String(80), nullable=True)
    dual_control = Column(Boolean, nullable=False, default=False)
    status = Column(String(20), nullable=False, default="available")  # available/garage/breakdown
    odometer = Column(Integer, nullable=False, default=0)
    active = Column(Boolean, nullable=False, default=True)


class InstructorLeave(Base):
    """Instructor sick/planned leave intervals."""

    __tablename__ = "instructor_leave"

    id = Column(Integer, primary_key=True, index=True)
    instructor_id = Column(Integer, ForeignKey("instructors.id"), nullable=False, index=True)
    date_from = Column(Date, nullable=False, index=True)
    date_to = Column(Date, nullable=False, index=True)
    reason = Column(Text, nullable=True)


class VehicleDowntime(Base):
    """Planned or unplanned vehicle garage/service downtime."""

    __tablename__ = "vehicle_downtime"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    date_from = Column(Date, nullable=False, index=True)
    date_to = Column(Date, nullable=False, index=True)
    reason = Column(String(40), nullable=False, default="garage")  # garage/service/other


class Breakdown(Base):
    """Vehicle breakdown incidents."""

    __tablename__ = "breakdowns"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    reported_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    reported_at = Column(DateTime, nullable=False, default=_utcnow)
    description = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="open")  # open/resolved
    resolved_at = Column(DateTime, nullable=True)


class Fine(Base):
    """Traffic challans/fines, optionally traced to an instructor and learner."""

    __tablename__ = "fines"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    challan_no = Column(String(60), nullable=False, unique=True, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    offence = Column(Text, nullable=False)
    offence_at = Column(DateTime, nullable=False, index=True)
    status = Column(String(20), nullable=False, default="open")  # open/paid/contested
    traced_instructor_id = Column(Integer, ForeignKey("instructors.id"), nullable=True)
    traced_learner_id = Column(Integer, ForeignKey("learners.id"), nullable=True)
    traced_lesson_id = Column(Integer, nullable=True)  # soft reference to lessons.id
    trace_note = Column(Text, nullable=True)
