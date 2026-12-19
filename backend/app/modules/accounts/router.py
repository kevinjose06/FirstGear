from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.accounts import service
from app.modules.accounts.models import User
from app.modules.accounts.schemas import LoginRequest, TokenResponse, UserOut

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
