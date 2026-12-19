"""Pydantic schemas for the vehiclecare module."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class VehicleDocumentCreate(BaseModel):
    vehicle_id: int
    kind: Literal["insurance", "puc", "rc", "fitness"]
    number: str | None = None
    issued_on: date | None = None
    expires_on: date
    cost: int = Field(default=0, ge=0)
    file_path: str | None = None


class ServiceRecordCreate(BaseModel):
    vehicle_id: int
    kind: str = "service"
    done_on: date | None = None
    odometer: int = Field(default=0, ge=0)
    cost: int = Field(default=0, ge=0)
    next_due_on: date | None = None
    next_due_odometer: int | None = None
    notes: str | None = None


class FuelLogCreate(BaseModel):
    vehicle_id: int
    litres: float = Field(gt=0)
    amount: int = Field(gt=0)
    odometer: int = Field(default=0, ge=0)
    filled_at: datetime | None = None
    filled_by_instructor_id: int | None = None
