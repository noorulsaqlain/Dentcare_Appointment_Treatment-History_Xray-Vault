from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase
from app.schemas.invoice import InvoiceCreateSchema, PaymentRecordSchema
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event
from app.services.record_access import clinic_scope, get_linked_patient, is_same_record_id
from app.services.sequence_service import next_daily_identifier
from app.services.reference_lookup import reference_ids, load_reference_map


async def generate_invoice_number(db: AsyncDatabase, clinic_id: str) -> str:
    """Generates sequential invoice identifier: INV-YYYYMMDD-XXXX."""
    today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    return await next_daily_identifier(db, db.invoices, clinic_id, "invoiceNumber", "INV", today_str, "invoice")


async def get_invoices(
    db: AsyncDatabase,
    user: Dict[str, Any],
    patient_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    page: int = 1,
    limit: int = 20
) -> Dict[str, Any]:
    """Retrieves list of invoices scoped by clinic / patient role."""
    limit = max(1, min(int(limit), 100))
    filters: List[Dict[str, Any]] = [clinic_scope(user)]
    user_role = user.get("role", "patient")

    if user_role == "patient":
        patient_doc = await get_linked_patient(db, user)
        if patient_doc:
            filters.append({"patientId": patient_doc["_id"]})
        else:
            return {"success": True, "count": 0, "total": 0, "page": page, "limit": limit, "pagination": {"page": page, "limit": limit, "total": 0, "totalPages": 0}, "data": []}
    elif patient_id:
        if not ObjectId.is_valid(patient_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")
        filters.append({"patientId": ObjectId(patient_id)})

    if status_filter:
        if status_filter not in {"pending", "partial", "paid", "overdue"}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid invoice status filter")
        if status_filter == "overdue":
            filters.append({"balance": {"$gt": 0}})
            filters.append({"dueDate": {"$lt": datetime.now(timezone.utc).strftime("%Y-%m-%d")}})
        else:
            filters.append({"status": status_filter})

    query: Dict[str, Any] = filters[0] if len(filters) == 1 else {"$and": filters}

    total = await db.invoices.count_documents(query)
    skip = (page - 1) * limit if limit > 0 else 0

    cursor = db.invoices.find(query).sort("createdAt", -1)
    if limit > 0:
        cursor = cursor.skip(skip).limit(limit)

    raw_list = await cursor.to_list(length=limit if limit > 0 else None)
    patients = await load_reference_map(
        db.patients, reference_ids(raw_list, "patientId"), clinic_scope(user),
        {"name": 1, "firstName": 1, "lastName": 1, "patientNumber": 1, "phone": 1, "email": 1},
    )
    results = []
    for inv in raw_list:
        doc = serialize_doc(inv)
        if float(inv.get("balance", 0) or 0) > 0 and str(inv.get("dueDate", "")) < datetime.now(timezone.utc).strftime("%Y-%m-%d"):
            doc["status"] = "overdue"
        # Populate patient summary
        pat_id = inv.get("patientId")
        if pat_id and isinstance(pat_id, ObjectId):
            pat = patients.get(pat_id)
            if pat:
                doc["patient"] = serialize_doc(pat)
        results.append(doc)

    return {
        "success": True,
        "count": len(results),
        "total": total,
        "page": page,
        "limit": limit,
        "pagination": {"page": page, "limit": limit, "total": total, "totalPages": (total + limit - 1) // limit},
        "data": results
    }


async def create_invoice(
    db: AsyncDatabase,
    data: InvoiceCreateSchema,
    user: Dict[str, Any],
    ip_address: Optional[str] = None
) -> Dict[str, Any]:
    """Creates a new invoice from patient treatments."""
    if not data.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="An invoice requires at least one item")
    if not ObjectId.is_valid(data.patientId):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")

    clinic_id = user.get("clinicId")
    if not clinic_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account is not assigned to a clinic")
    patient = await db.patients.find_one(clinic_scope(user, {"_id": ObjectId(data.patientId)}))
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    calculated_subtotal = round(sum(float(item.total) for item in data.items), 2)
    if any(abs(float(item.total) - float(item.unitPrice) * int(item.quantity)) > 0.01 for item in data.items):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invoice item totals do not match quantity and unit price")
    if abs(calculated_subtotal - float(data.subtotal)) > 0.01:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invoice subtotal does not match the selected items")
    calculated_total = round(calculated_subtotal + float(data.tax) - float(data.discount), 2)
    if calculated_total < 0 or abs(calculated_total - float(data.total)) > 0.01:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invoice total does not match its subtotal, tax, and discount")

    invoice_number = await generate_invoice_number(db, str(clinic_id))
    now = datetime.now(timezone.utc)
    invoice_doc = {
        "invoiceNumber": invoice_number,
        "patientId": ObjectId(data.patientId),
        "clinicId": clinic_id,
        "status": "pending",
        "dueDate": data.dueDate or now.strftime("%Y-%m-%d"),
        "items": [item.model_dump() for item in data.items],
        "subtotal": calculated_subtotal,
        "tax": round(data.tax, 2),
        "discount": round(data.discount, 2),
        "total": calculated_total,
        "amountPaid": 0.0,
        "balance": calculated_total,
        "notes": data.notes or "",
        "payments": [],
        "createdBy": ObjectId(user["id"]) if ObjectId.is_valid(user.get("id")) else None,
        "createdAt": now,
        "updatedAt": now
    }

    res = await db.invoices.insert_one(invoice_doc)
    invoice_doc["_id"] = res.inserted_id

    await log_audit_event(
        db=db,
        action="CREATE_INVOICE",
        entity="Invoice",
        entity_id=str(res.inserted_id),
        user=user,
        details={"invoiceNumber": invoice_number, "total": data.total},
        ip_address=ip_address
    )

    result = serialize_doc(invoice_doc)
    result["patient"] = serialize_doc(patient)
    return {"success": True, "data": result}


async def get_invoice_by_id(
    db: AsyncDatabase,
    invoice_id: str,
    user: Dict[str, Any]
) -> Dict[str, Any]:
    """Retrieves single invoice with patient data."""
    if not ObjectId.is_valid(invoice_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    inv = await db.invoices.find_one(clinic_scope(user, {"_id": ObjectId(invoice_id)}))
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    doc = serialize_doc(inv)
    if float(inv.get("balance", 0) or 0) > 0 and str(inv.get("dueDate", "")) < datetime.now(timezone.utc).strftime("%Y-%m-%d"):
        doc["status"] = "overdue"
    pat = await db.patients.find_one(clinic_scope(user, {"_id": inv["patientId"]}))
    if pat:
        doc["patient"] = serialize_doc(pat)

    if user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, user)
        if not pat or not linked_patient or not is_same_record_id(pat.get("_id"), linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    return {"success": True, "data": doc}


async def record_payment(
    db: AsyncDatabase,
    invoice_id: str,
    data: PaymentRecordSchema,
    user: Dict[str, Any],
    ip_address: Optional[str] = None
) -> Dict[str, Any]:
    """Records payment, updates amountPaid, balance, and invoice status."""
    if not ObjectId.is_valid(invoice_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    inv = await db.invoices.find_one(clinic_scope(user, {"_id": ObjectId(invoice_id)}))
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    new_amount_paid = round(float(inv.get("amountPaid", 0.0)) + float(data.amount), 2)
    total = float(inv.get("total", 0.0))
    current_balance = round(float(inv.get("balance", total - float(inv.get("amountPaid", 0.0)))), 2)
    if float(data.amount) > current_balance:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Payment exceeds the outstanding balance")
    new_balance = max(0.0, round(total - new_amount_paid, 2))

    new_status = "paid" if new_balance <= 0.0 else "partial"
    now = datetime.now(timezone.utc)

    payment_entry = {
        "amount": round(data.amount, 2),
        "method": data.method,
        "notes": data.notes or "",
        "date": data.date or now.strftime("%Y-%m-%d %H:%M"),
        "recordedBy": user.get("name", "Staff")
    }

    updated = await db.invoices.find_one_and_update(
        clinic_scope(user, {
            "_id": ObjectId(invoice_id),
            "amountPaid": float(inv.get("amountPaid", 0.0)),
            "balance": {"$gte": float(data.amount)},
        }),
        {
            "$set": {
                "amountPaid": new_amount_paid,
                "balance": new_balance,
                "status": new_status,
                "updatedAt": now
            },
            "$push": {"payments": payment_entry}
        },
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invoice balance changed. Refresh and retry the payment")

    await log_audit_event(
        db=db,
        action="RECORD_PAYMENT",
        entity="Invoice",
        entity_id=invoice_id,
        user=user,
        details={"paymentAmount": data.amount, "newBalance": new_balance, "newStatus": new_status},
        ip_address=ip_address
    )

    doc = serialize_doc(updated)
    pat = await db.patients.find_one(clinic_scope(user, {"_id": inv["patientId"]}))
    if pat:
        doc["patient"] = serialize_doc(pat)

    return {"success": True, "data": doc}

