from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.db import get_db
from app.core.deps import get_current_user, require_roles
from app.modules.billing import service
from app.modules.billing.models import InstructorPayout
from app.modules.billing.schemas import InvoiceLineOut, InvoiceOut, PaymentCreate, PaymentOut, PayoutOut

router = APIRouter()

@router.get("/invoices", response_model=list[InvoiceOut])
def list_invoices(learner_id: int | None = None, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner", "learner", "parent"))):
    return service.list_invoices(db, learner_id)

@router.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int, db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner", "learner", "parent"))):
    res = service.get_invoice_detail(db, invoice_id)
    return {
        "invoice": InvoiceOut.model_validate(res["invoice"]),
        "lines": [InvoiceLineOut.model_validate(l) for l in res["lines"]],
        "payments": [PaymentOut.model_validate(p) for p in res["payments"]],
    }

@router.post("/payments", response_model=PaymentOut)
def record_payment(payload: PaymentCreate, db: Session = Depends(get_db), user=Depends(require_roles("staff", "owner"))):
    return service.record_payment(db, payload, received_by=user.id)

@router.get("/outstanding/{learner_id}")
def outstanding(learner_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    return {"learner_id": learner_id, "outstanding": service.outstanding_for_learner(db, learner_id)}

@router.get("/payouts", response_model=list[PayoutOut])
def list_payouts(db: Session = Depends(get_db), _=Depends(require_roles("staff", "owner"))):
    return db.query(InstructorPayout).order_by(InstructorPayout.id.desc()).all()

@router.post("/payouts/generate", response_model=list[PayoutOut])
def generate_payouts(period_from: date, period_to: date, db: Session = Depends(get_db), _=Depends(require_roles("owner", "staff"))):
    return service.generate_payouts(db, period_from, period_to)

@router.patch("/payouts/{payout_id}/pay", response_model=PayoutOut)
def pay_payout(payout_id: int, db: Session = Depends(get_db), _=Depends(require_roles("owner", "staff"))):
    return service.mark_payout_paid(db, payout_id)
