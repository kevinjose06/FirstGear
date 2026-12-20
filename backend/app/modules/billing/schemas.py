from datetime import date, datetime
from pydantic import BaseModel, ConfigDict

class InvoiceLineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    invoice_id: int
    kind: str
    description: str
    qty: int
    rate: int
    taxable_value: int
    cgst: int
    sgst: int
    amount: int
    taxable: bool

class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    learner_id: int
    enrollment_id: int | None = None
    number: str
    issued_at: datetime
    status: str
    taxable_total: int
    gst_total: int
    govt_fee_total: int
    total: int
    paid_amount: int
    share_token: str | None = None

class PaymentCreate(BaseModel):
    invoice_id: int
    amount: int
    mode: str = "upi"
    reference: str | None = None

class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    invoice_id: int
    learner_id: int
    amount: int
    mode: str
    reference: str | None = None
    received_at: datetime

class PayoutOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    instructor_id: int
    period_from: date
    period_to: date
    hours: int
    rate: int
    amount: int
    status: str
