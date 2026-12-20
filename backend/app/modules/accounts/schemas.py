from pydantic import BaseModel, ConfigDict

class LoginRequest(BaseModel):
    phone: str
    otp: str

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    phone: str
    role: str
    learner_id: int | None = None
    instructor_id: int | None = None
    active: bool

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class UserCreate(BaseModel):
    name: str
    phone: str
    role: str = "staff"
    learner_id: int | None = None
    instructor_id: int | None = None

class UserUpdate(BaseModel):
    name: str | None = None
    role: str | None = None
    active: bool | None = None
