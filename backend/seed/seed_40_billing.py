import uuid
from sqlalchemy.orm import Session
from app.modules.billing.logic import format_invoice_number, split_inclusive_gst
from app.modules.billing.models import Invoice, InvoiceLine, Payment, PaymentPlan
from app.modules.learners.models import Course, Enrollment

def run(db: Session):
    enrollments = db.query(Enrollment).order_by(Enrollment.id).all()
    courses = {c.id: c for c in db.query(Course).all()}

    for idx, enr in enumerate(enrollments, start=1):
        course = courses.get(enr.course_id)
        if not course or course.price <= 0:
            continue

        taxable, cgst, sgst = split_inclusive_gst(course.price)
        paid = course.price if idx % 3 != 0 else (course.price // 2)
        status = "paid" if paid >= course.price else "partial"

        inv = Invoice(
            learner_id=enr.learner_id,
            enrollment_id=enr.id,
            number=format_invoice_number(idx),
            status=status,
            taxable_total=taxable,
            gst_total=cgst + sgst,
            govt_fee_total=0,
            total=course.price,
            paid_amount=paid,
            share_token=uuid.uuid4().hex[:16],
        )
        db.add(inv)
        db.flush()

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

        db.add(PaymentPlan(
            enrollment_id=enr.id,
            installment_no=1,
            amount=paid,
            due_trigger="joining",
            status="paid",
        ))
        if paid < course.price:
            db.add(PaymentPlan(
                enrollment_id=enr.id,
                installment_no=2,
                amount=course.price - paid,
                due_trigger="before_test",
                status="due",
            ))

        db.add(Payment(
            invoice_id=inv.id,
            learner_id=enr.learner_id,
            amount=paid,
            mode=["upi", "cash", "card"][idx % 3],
            reference=f"REF-{1000 + idx}",
        ))
