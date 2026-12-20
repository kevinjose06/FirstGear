from datetime import date, datetime
from pydantic import BaseModel, ConfigDict

class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actor_user_id: int | None = None
    actor_name: str
    actor_role: str
    action: str
    entity_type: str
    entity_id: int | None = None
    before_json: str | None = None
    after_json: str | None = None
    reason: str | None = None
    created_at: datetime

class CustomFieldDefCreate(BaseModel):
    entity_type: str
    field_key: str
    label: str
    field_type: str = "text"
    options: list[str] = []
    required: bool = False

class CustomFieldDefOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    entity_type: str
    field_key: str
    label: str
    field_type: str
    options_json: str
    required: bool
    active: bool
    created_at: datetime

class CustomFieldValuesUpsert(BaseModel):
    values: dict[str, str]

class WaitlistCreate(BaseModel):
    learner_id: int
    enrollment_id: int | None = None
    preferred_date: date
    preferred_slot: str = "morning"
    vehicle_kind: str = "car"
    instructor_gender: str | None = None
    pickup_required: bool = False
    priority_label: str = "normal"
    notes: str | None = None

class WaitlistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    learner_id: int
    enrollment_id: int | None = None
    preferred_date: date
    preferred_slot: str
    vehicle_kind: str
    instructor_gender: str | None = None
    pickup_required: bool
    priority_label: str
    priority_score: int
    status: str
    notes: str | None = None
    created_at: datetime

class SettingUpdate(BaseModel):
    value: str
    description: str | None = None

class SettingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    key: str
    value: str
    description: str | None = None
    updated_at: datetime

class ErrorLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    path: str
    method: str
    status_code: int
    error_type: str
    message: str
    user_id: int | None = None
    resolved: bool
    created_at: datetime
