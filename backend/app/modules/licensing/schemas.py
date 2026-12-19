"""Pydantic schemas for the licensing module."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LicenceCaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    learner_id: int
    enrollment_id: int | None = None
    stage: str
    ll_number: str | None = None
    ll_test_date: date | None = None
    ll_issue_date: date | None = None
    ll_expiry_date: date | None = None
    earliest_test_date: date | None = None
    rto_test_date: date | None = None
    rto_test_slot: str | None = None
    test_vehicle_id: int | None = None
    test_lesson_id: int | None = None
    attempt_no: int
    school_handles_paperwork: bool
    notes: str | None = None
    updated_at: datetime | None = None
    learner_name: str | None = None
    learner_phone: str | None = None
    days_left: int | None = None
    alert_level: str | None = None


class LicenceCasePatch(BaseModel):
    stage: str | None = None
    ll_number: str | None = None
    ll_test_date: date | None = None
    ll_issue_date: date | None = None
    school_handles_paperwork: bool | None = None
    notes: str | None = None


class BookTestRequest(BaseModel):
    test_date: date
    slot: str = Field(default="09:00", description="HH:MM start time")
    override_dues: bool = False


class TestResultRequest(BaseModel):
    result: Literal["pass", "fail"]
    remarks: str | None = None


class LicenceFeeCreate(BaseModel):
    kind: Literal["ll_fee", "test_fee", "licence_fee"]
    amount: int = Field(gt=0)
    paid_on: date | None = None


class TestAttemptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    attempt_no: int
    test_date: date
    vehicle_id: int | None = None
    result: str
    remarks: str | None = None


class LicenceFeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    kind: str
    amount: int
    paid_on: date
