from typing import List, Optional, Literal
from pydantic import Field
from datetime import datetime
from app.schemas.base import SafeInputModel


InvoiceStatus = Literal["pending", "partial", "paid", "overdue"]
PaymentMethod = Literal["cash", "card", "insurance", "bank_transfer", "other"]


class InvoiceItemSchema(SafeInputModel):
    treatmentId: Optional[str] = Field(None, max_length=64)
    description: str = Field(..., min_length=1, max_length=240)
    unitPrice: float = Field(..., ge=0)
    quantity: int = Field(default=1, ge=1)
    total: float = Field(..., ge=0)


class PaymentRecordSchema(SafeInputModel):
    amount: float = Field(..., gt=0)
    method: PaymentMethod = "card"
    notes: Optional[str] = Field("", max_length=1000)
    date: Optional[str] = Field(None, max_length=32)


class InvoiceCreateSchema(SafeInputModel):
    patientId: str = Field(..., min_length=24, max_length=64)
    items: List[InvoiceItemSchema] = Field(..., min_length=1, max_length=100)
    subtotal: float = Field(..., ge=0)
    tax: float = Field(default=0.0, ge=0)
    discount: float = Field(default=0.0, ge=0)
    total: float = Field(..., ge=0)
    dueDate: Optional[str] = Field(None, max_length=32)
    notes: Optional[str] = Field("", max_length=2000)

