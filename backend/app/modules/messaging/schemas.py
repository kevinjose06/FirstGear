from datetime import datetime
from pydantic import BaseModel, ConfigDict

class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    learner_id: int | None = None
    user_id: int | None = None
    target: str
    phone: str | None = None
    template_key: str
    params_json: str
    body: str
    direction: str
    severity: str
    created_at: datetime
    read_at: datetime | None = None

class SimulatorSendRequest(BaseModel):
    phone: str
    text: str
