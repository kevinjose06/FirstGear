"""Pydantic schemas for the scheduling module."""

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class SlotInstructorOption(BaseModel):
    id: int
    name: str
    gender: str
    vehicle_id: int
    vehicle_label: str


class FreeSlotOut(BaseModel):
    start: datetime
    end: datetime
    duration_min: int
    instructors: List[SlotInstructorOption]


class LessonCreate(BaseModel):
    learner_id: int
    enrollment_id: Optional[int] = None
    instructor_id: int
    vehicle_id: int
    kind: str = "regular"  # trial/regular/refresher/rto_test
    start_at: datetime
    pickup: bool = False
    pickup_address: Optional[str] = None


class LessonMove(BaseModel):
    new_start_at: datetime
    new_instructor_id: Optional[int] = None
    new_vehicle_id: Optional[int] = None
    reason: Optional[str] = "learner_request"


class LessonCancel(BaseModel):
    waive_late: bool = False
    reason: Optional[str] = None


class LessonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    learner_id: int
    enrollment_id: Optional[int] = None
    instructor_id: int
    vehicle_id: int
    kind: str
    start_at: datetime
    end_at: datetime
    duration_min: int
    block_start_at: datetime
    status: str
    is_extra: bool
    pickup: bool
    pickup_address: Optional[str] = None
    lesson_no: Optional[int] = None
    created_by: Optional[int] = None
    cancelled_at: Optional[datetime] = None
    cancel_reason: Optional[str] = None


class BalanceOut(BaseModel):
    enrollment_id: int
    lessons_total: int
    lessons_used: int
    lessons_booked: int
    lessons_remaining: int
    extra_lesson_price: float
    status: str


class BoardOut(BaseModel):
    date: date
    instructors: List[dict]
    vehicles: List[dict]
    lessons: List[LessonOut]


class ReminderRunOut(BaseModel):
    reminders_sent: int
    lesson_ids: List[int]
