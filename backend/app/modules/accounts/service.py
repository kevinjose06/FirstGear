from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.core.config import DEFAULT_OTP
from app.core.security import create_access_token
from app.modules.accounts.models import User
from app.modules.accounts.schemas import UserCreate, UserUpdate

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

def list_users(db: Session, role: str | None = None) -> list[User]:
    q = db.query(User)
    if role:
        q = q.filter(User.role == role)
    return q.order_by(User.role, User.id).all()

def create_user(db: Session, data: UserCreate) -> User:
    if db.query(User).filter(User.phone == data.phone.strip()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Phone already registered")
    user = User(
        name=data.name.strip(),
        phone=data.phone.strip(),
        role=data.role,
        learner_id=data.learner_id,
        instructor_id=data.instructor_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def update_user(db: Session, user_id: int, data: UserUpdate) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(user, k, v)
    db.commit()
    db.refresh(user)
    return user
