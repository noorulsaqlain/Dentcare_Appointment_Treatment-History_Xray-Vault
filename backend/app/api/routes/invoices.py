from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from pymongo.asynchronous.database import AsyncDatabase
from app.api.deps import get_current_user, require_roles
from app.database.connection import get_database
from app.schemas.invoice import InvoiceCreateSchema, PaymentRecordSchema
from app.services import invoice_service

router = APIRouter(prefix="/invoices", tags=["Billing"])


@router.get("", status_code=status.HTTP_200_OK)
@router.get("/", status_code=status.HTTP_200_OK, include_in_schema=False)
async def list_invoices(
    patient: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
):
    return await invoice_service.get_invoices(
        db=db, user=current_user, patient_id=patient,
        status_filter=status_filter, page=page, limit=limit,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
@router.post("/", status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_invoice(
    data: InvoiceCreateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "receptionist")),
    db: AsyncDatabase = Depends(get_database),
):
    ip_address = request.client.host if request.client else None
    return await invoice_service.create_invoice(db, data, current_user, ip_address)


@router.get("/{invoice_id}", status_code=status.HTTP_200_OK)
async def get_invoice(
    invoice_id: str,
    current_user: dict = Depends(require_roles("administrator", "receptionist", "patient")),
    db: AsyncDatabase = Depends(get_database),
):
    return await invoice_service.get_invoice_by_id(db, invoice_id, current_user)


@router.post("/{invoice_id}/payments", status_code=status.HTTP_200_OK)
async def add_payment(
    invoice_id: str,
    data: PaymentRecordSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "receptionist")),
    db: AsyncDatabase = Depends(get_database),
):
    ip_address = request.client.host if request.client else None
    return await invoice_service.record_payment(db, invoice_id, data, current_user, ip_address)
