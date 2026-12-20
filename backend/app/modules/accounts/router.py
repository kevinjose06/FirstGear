from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.db import get_db
from app.core.deps import get_current_user, require_roles
from app.modules.accounts import service
from app.modules.accounts.models import User
from app.modules.accounts.schemas import LoginRequest, TokenResponse, UserCreate, UserOut, UserUpdate

router = APIRouter()

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    token, user = service.login_with_otp(db, payload.phone, payload.otp)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user

@router.get("/demo-users", response_model=list[UserOut])
def demo_users(db: Session = Depends(get_db)):
    return service.list_demo_users(db)

@router.get("/users", response_model=list[UserOut])
def list_users(role: str | None = None, db: Session = Depends(get_db), _=Depends(require_roles("owner", "staff"))):
    return service.list_users(db, role)

@router.post("/users", response_model=UserOut)
def create_user(payload: UserCreate, db: Session = Depends(get_db), _=Depends(require_roles("owner", "staff"))):
    return service.create_user(db, payload)

@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db), _=Depends(require_roles("owner"))):
    return service.update_user(db, user_id, payload)
