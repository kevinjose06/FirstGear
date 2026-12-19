from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.config import DEFAULT_OTP
from app.core.security import create_access_token
from app.modules.accounts.models import User
from app.modules.accounts.schemas import UserCreate, UserUpdate

def _find_or_provision_user(db: Session, phone: str) -> User | None:
    user = db.query(User).filter(User.phone == phone, User.active == True).first()
    if user:
        return user

    # Look up in learners table (by learner phone or parent phone)
    learner = db.execute(
        text("SELECT id, name, phone, parent_name, parent_phone FROM learners WHERE phone = :p OR parent_phone = :p LIMIT 1"),
        {"p": phone},
    ).mappings().first()
    if learner:
        if learner["phone"] == phone:
            user = User(name=learner["name"], phone=phone, role="learner", learner_id=learner["id"])
        else:
            user = User(name=learner["parent_name"] or f"Parent of {learner['name']}", phone=phone, role="parent", learner_id=learner["id"])
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    # Look up in instructors table
    try:
        inst = db.execute(
            text("SELECT id, name, phone FROM instructors WHERE phone = :p AND active = 1 LIMIT 1"),
            {"p": phone},
        ).mappings().first()
        if inst:
            user = User(name=inst["name"], phone=phone, role="instructor", instructor_id=inst["id"])
            db.add(user)
            db.commit()
            db.refresh(user)
            return user
    except Exception:
        pass

    return None

def login_with_otp(db: Session, phone: str, otp: str) -> tuple[str, User]:
    if otp != DEFAULT_OTP:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid OTP")
    user = _find_or_provision_user(db, phone.strip())
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No account found for this phone number")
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
