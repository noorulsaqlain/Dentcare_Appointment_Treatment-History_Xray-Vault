from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime


InvoiceStatus = Literal["pending", "partial", "paid", "overdue"]
PaymentMethod = Literal["cash", "card", "insurance", "bank_transfer", "other"]


class InvoiceItemSchema(BaseModel):
    treatmentId: Optional[str] = None
    description: str
    unitPrice: float = Field(..., ge=0)
    quantity: int = Field(default=1, ge=1)
    total: float = Field(..., ge=0)


class PaymentRecordSchema(BaseModel):
    amount: float = Field(..., gt=0)
    method: PaymentMethod = "card"
    notes: Optional[str] = ""
    date: Optional[str] = None


class InvoiceCreateSchema(BaseModel):
    patientId: str
    items: List[InvoiceItemSchema]
    subtotal: float = Field(..., ge=0)
    tax: float = Field(default=0.0, ge=0)
    discount: float = Field(default=0.0, ge=0)
    total: float = Field(..., ge=0)
    dueDate: Optional[str] = None
    notes: Optional[str] = ""

