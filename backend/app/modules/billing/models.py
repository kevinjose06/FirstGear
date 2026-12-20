from datetime import date, datetime, timezone
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.db import Base

def utcnow() -> datetime:
    return datetime.now(timezone.utc)

class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learners.id"), index=True, nullable=False)
    enrollment_id: Mapped[int | None] = mapped_column(ForeignKey("enrollments.id"), nullable=True)
    number: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)  # FG-2026-0001
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="issued", nullable=False)  # issued/partial/paid
    taxable_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    gst_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    govt_fee_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    paid_amount: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    share_token: Mapped[str | None] = mapped_column(String(64), nullable=True)

class InvoiceLine(Base):
    __tablename__ = "invoice_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)  # course_fee/extra_lesson/refresher/licence_service/govt_fee/retest
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    qty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    rate: Mapped[int] = mapped_column(Integer, nullable=False)
    taxable_value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cgst: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sgst: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    taxable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

class PaymentPlan(Base):
    __tablename__ = "payment_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"), index=True, nullable=False)
    installment_no: Mapped[int] = mapped_column(Integer, nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    due_trigger: Mapped[str] = mapped_column(String(30), default="joining", nullable=False)  # joining/before_test/on_demand
    status: Mapped[str] = mapped_column(String(20), default="due", nullable=False)  # due/paid

class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"), index=True, nullable=False)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learners.id"), index=True, nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    mode: Mapped[str] = mapped_column(String(20), default="upi", nullable=False)  # cash/card/upi
    reference: Mapped[str | None] = mapped_column(String(80), nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    received_by: Mapped[int | None] = mapped_column(Integer, nullable=True)

class InstructorPayout(Base):
    __tablename__ = "instructor_payouts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    instructor_id: Mapped[int] = mapped_column(ForeignKey("instructors.id"), index=True, nullable=False)
    period_from: Mapped[date] = mapped_column(Date, nullable=False)
    period_to: Mapped[date] = mapped_column(Date, nullable=False)
    hours: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rate: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    amount: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)  # draft/paid
