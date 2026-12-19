from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.core.config import DEFAULT_OTP
from app.core.security import create_access_token
from app.modules.accounts.models import User

def login_with_otp(db: Session, phone: str, otp: str) -> tuple[str, User]:
    if otp != DEFAULT_OTP:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid OTP")
    user = db.query(User).filter(User.phone == phone.strip(), User.active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    token = create_access_token({"user_id": user.id, "role": user.role})
    return token, user

def list_demo_users(db: Session) -> list[User]:
    return db.query(User).filter(User.active == True).order_by(User.role, User.id).all()
