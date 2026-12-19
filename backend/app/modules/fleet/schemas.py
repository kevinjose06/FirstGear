"""Pydantic schemas for the fleet module."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# --- Instructors ---

class InstructorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    phone: str = Field(..., min_length=5, max_length=20)
    gender: str = "other"
    shift: str = "full"
    skills: str = "car"
    hourly_pay: Decimal = Decimal("250.00")
    active: bool = True


class InstructorUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    gender: Optional[str] = None
    shift: Optional[str] = None
    skills: Optional[str] = None
    hourly_pay: Optional[Decimal] = None
    active: Optional[bool] = None


class InstructorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    phone: str
    gender: str
    shift: str
    skills: str
    hourly_pay: Decimal
    active: bool


class InstructorLeaveCreate(BaseModel):
    date_from: date
    date_to: date
    reason: Optional[str] = None


class InstructorLeaveOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    instructor_id: int
    date_from: date
    date_to: date
    reason: Optional[str] = None


# --- Vehicles ---

class VehicleCreate(BaseModel):
    label: str = Field(..., min_length=1, max_length=60)
    reg_no: str = Field(..., min_length=4, max_length=30)
    kind: str  # car / scooter
    model: Optional[str] = None
    dual_control: bool = False
    status: str = "available"
    odometer: int = 0
    active: bool = True


class VehicleUpdate(BaseModel):
    label: Optional[str] = None
    reg_no: Optional[str] = None
    kind: Optional[str] = None
    model: Optional[str] = None
    dual_control: Optional[bool] = None
    status: Optional[str] = None
    odometer: Optional[int] = None
    active: Optional[bool] = None


class VehicleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    reg_no: str
    kind: str
    model: Optional[str] = None
    dual_control: bool
    status: str
    odometer: int
    active: bool


class VehicleDowntimeCreate(BaseModel):
    date_from: date
    date_to: date
    reason: str = "garage"


class VehicleDowntimeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    date_from: date
    date_to: date
    reason: str


# --- Breakdowns ---

class BreakdownCreate(BaseModel):
    vehicle_id: int
    description: str
    reported_at: Optional[datetime] = None


class BreakdownUpdate(BaseModel):
    description: Optional[str] = None
    status: Optional[str] = None  # open / resolved


class BreakdownOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    reported_by: Optional[int] = None
    reported_at: datetime
    description: str
    status: str
    resolved_at: Optional[datetime] = None


class BreakdownStatOut(BaseModel):
    vehicle_id: int
    label: str
    kind: str
    open_count: int
    total_count: int


# --- Fines ---

class FineCreate(BaseModel):
    vehicle_id: int
    challan_no: str
    amount: Decimal
    offence: str
    offence_at: datetime


class FineUpdate(BaseModel):
    status: Optional[str] = None  # open / paid / contested
    offence: Optional[str] = None
    amount: Optional[Decimal] = None


class FineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    challan_no: str
    amount: Decimal
    offence: str
    offence_at: datetime
    status: str
    traced_instructor_id: Optional[int] = None
    traced_learner_id: Optional[int] = None
    traced_lesson_id: Optional[int] = None
    trace_note: Optional[str] = None
