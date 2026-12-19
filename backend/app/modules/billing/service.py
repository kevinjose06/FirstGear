import uuid
from datetime import date
from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.events import publish
from app.modules.billing.logic import compute_payout, format_invoice_number, split_inclusive_gst
from app.modules.billing.models import InstructorPayout, Invoice, InvoiceLine, Payment, PaymentPlan
from app.modules.billing.schemas import PaymentCreate
from app.modules.learners.models import Course, Enrollment

def _next_invoice_no(db: Session) -> str:
    last = db.query(Invoice).order_by(Invoice.id.desc()).first()
    return format_invoice_number((last.id if last else 0) + 1)

def _recalc_invoice(db: Session, inv: Invoice):
    lines = db.query(InvoiceLine).filter(InvoiceLine.invoice_id == inv.id).all()
    inv.taxable_total = sum(l.taxable_value for l in lines if l.taxable)
    inv.gst_total = sum(l.cgst + l.sgst for l in lines if l.taxable)
    inv.govt_fee_total = sum(l.amount for l in lines if not l.taxable)
    inv.total = sum(l.amount for l in lines)
    if inv.paid_amount >= inv.total and inv.total > 0:
        inv.status = "paid"
    elif inv.paid_amount > 0:
        inv.status = "partial"
    else:
        inv.status = "issued"

def outstanding_for_learner(db: Session, learner_id: int) -> int:
    invs = db.query(Invoice).filter(Invoice.learner_id == learner_id).all()
    return sum(max(0, i.total - i.paid_amount) for i in invs)

def create_invoice_for_enrollment(db: Session, enrollment_id: int, learner_id: int, course_id: int) -> Invoice:
    enr = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
    course = db.query(Course).filter(Course.id == course_id).first()
    if not enr or not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment or course not found")

    inv = Invoice(
        learner_id=learner_id,
        enrollment_id=enrollment_id,
        number=_next_invoice_no(db),
        share_token=uuid.uuid4().hex[:16],
    )
    db.add(inv)
    db.flush()

    taxable, cgst, sgst = split_inclusive_gst(course.price)
    db.add(InvoiceLine(
        invoice_id=inv.id,
        kind="course_fee",
        description=f"{course.name} ({course.code})",
        qty=1,
        rate=course.price,
        taxable_value=taxable,
        cgst=cgst,
        sgst=sgst,
        amount=course.price,
        taxable=True,
    ))

    if enr.plan == "half_half":
        half = course.price // 2
        db.add_all([
            PaymentPlan(enrollment_id=enr.id, installment_no=1, amount=half, due_trigger="joining", status="due"),
            PaymentPlan(enrollment_id=enr.id, installment_no=2, amount=course.price - half, due_trigger="before_test", status="due"),
        ])
    else:
        db.add(PaymentPlan(enrollment_id=enr.id, installment_no=1, amount=course.price, due_trigger="joining", status="due"))

    _recalc_invoice(db, inv)
    db.commit()
    db.refresh(inv)
    publish("invoice.issued", invoice_id=inv.id, learner_id=learner_id)
    return inv

def add_charge_line(db: Session, learner_id: int, kind: str, description: str, amount: int, taxable: bool = True) -> Invoice:
    inv = (
        db.query(Invoice)
        .filter(Invoice.learner_id == learner_id, Invoice.status != "paid")
        .order_by(Invoice.id.desc())
        .first()
    )
    if not inv:
        inv = Invoice(learner_id=learner_id, number=_next_invoice_no(db), share_token=uuid.uuid4().hex[:16])
        db.add(inv)
        db.flush()

    if taxable:
        taxable_val, cgst, sgst = split_inclusive_gst(amount)
    else:
        taxable_val, cgst, sgst = 0, 0, 0

    db.add(InvoiceLine(
        invoice_id=inv.id,
        kind=kind,
        description=description,
        qty=1,
        rate=amount,
        taxable_value=taxable_val,
        cgst=cgst,
        sgst=sgst,
        amount=amount,
        taxable=taxable,
    ))
    _recalc_invoice(db, inv)
    db.commit()
    db.refresh(inv)
    return inv

def record_payment(db: Session, data: PaymentCreate, received_by: int | None = None) -> Payment:
    inv = db.query(Invoice).filter(Invoice.id == data.invoice_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    if data.amount <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Amount must be positive")

    pay = Payment(
        invoice_id=inv.id,
        learner_id=inv.learner_id,
        amount=data.amount,
        mode=data.mode,
        reference=data.reference,
        received_by=received_by,
    )
    db.add(pay)
    inv.paid_amount += data.amount
    if inv.paid_amount >= inv.total:
        inv.status = "paid"
    elif inv.paid_amount > 0:
        inv.status = "partial"

    if inv.enrollment_id:
        plans = (
            db.query(PaymentPlan)
            .filter(PaymentPlan.enrollment_id == inv.enrollment_id, PaymentPlan.status == "due")
            .order_by(PaymentPlan.installment_no)
            .all()
        )
        rem = inv.paid_amount
        for p in plans:
            if rem >= p.amount:
                p.status = "paid"
                rem -= p.amount

    db.commit()
    db.refresh(pay)
    publish("payment.received", invoice_id=inv.id, payment_id=pay.id, learner_id=inv.learner_id)
    return pay

def list_invoices(db: Session, learner_id: int | None = None) -> list[Invoice]:
    q = db.query(Invoice)
    if learner_id is not None:
        q = q.filter(Invoice.learner_id == learner_id)
    return q.order_by(Invoice.id.desc()).all()

def get_invoice_detail(db: Session, invoice_id: int) -> dict:
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    lines = db.query(InvoiceLine).filter(InvoiceLine.invoice_id == inv.id).all()
    payments = db.query(Payment).filter(Payment.invoice_id == inv.id).all()
    return {"invoice": inv, "lines": lines, "payments": payments}

def generate_payouts(db: Session, period_from: date, period_to: date) -> list[InstructorPayout]:
    rows = db.execute(
        text(
            """
            SELECT i.id AS instructor_id, i.hourly_pay AS rate,
                   COALESCE(COUNT(l.id), 0) AS lessons_count
            FROM instructors i
            LEFT JOIN lessons l ON l.instructor_id = i.id AND l.status = 'completed'
            GROUP BY i.id, i.hourly_pay
            """
        )
    ).mappings().all()

    created = []
    for r in rows:
        hours = int(r["lessons_count"])
        rate = int(r["rate"] or 300)
        payout = InstructorPayout(
            instructor_id=r["instructor_id"],
            period_from=period_from,
            period_to=period_to,
            hours=hours,
            rate=rate,
            amount=compute_payout(hours, rate),
            status="draft",
        )
        db.add(payout)
        created.append(payout)
    db.commit()
    for p in created:
        db.refresh(p)
    return created

def mark_payout_paid(db: Session, payout_id: int) -> InstructorPayout:
    p = db.query(InstructorPayout).filter(InstructorPayout.id == payout_id).first()
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payout not found")
    p.status = "paid"
    db.commit()
    db.refresh(p)
    return p
