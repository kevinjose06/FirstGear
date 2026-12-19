from datetime import datetime, timezone
from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.db import Base

def utcnow() -> datetime:
    return datetime.now(timezone.utc)

class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    learner_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    target: Mapped[str] = mapped_column(String(30), default="learner", nullable=False)  # learner/parent/staff/owner/instructor
    phone: Mapped[str | None] = mapped_column(String(20), index=True, nullable=True)
    template_key: Mapped[str] = mapped_column(String(60), nullable=False)
    params_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    direction: Mapped[str] = mapped_column(String(10), default="out", nullable=False)  # out / in
    severity: Mapped[str] = mapped_column(String(20), default="info", nullable=False)  # info / warn / alert
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
