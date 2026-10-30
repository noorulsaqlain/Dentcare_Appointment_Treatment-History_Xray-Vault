from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase
from app.schemas.treatment import TreatmentCreateSchema, TreatmentUpdateSchema
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event


async def get_patient_treatments(
    db: AsyncDatabase,
    patient_id: str,
    user: Dict[str, Any]
) -> Dict[str, Any]:
    """Retrieves all treatments for a specific patient."""
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")

    query: Dict[str, Any] = {"patientId": ObjectId(patient_id)}
    clinic_id = user.get("clinicId")
    if clinic_id and ObjectId.is_valid(clinic_id):
        query["clinicId"] = ObjectId(clinic_id)

    raw_treatments = await db.treatments.find(query).sort("createdAt", -1).to_list(length=100)

    results = []
    for t in raw_treatments:
        serialized = serialize_doc(t)
        if "dentistId" in t and isinstance(t["dentistId"], ObjectId):
            dent = await db.users.find_one({"_id": t["dentistId"]}, {"name": 1, "specialization": 1})
            if dent:
                serialized["dentist"] = serialize_doc(dent)
        results.append(serialized)

    return {"success": True, "count": len(results), "data": results}


async def create_treatment(
    db: AsyncDatabase,
    data: TreatmentCreateSchema,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Creates a treatment record with tooth numbering validation and cost calculation."""
    if not ObjectId.is_valid(data.patientId):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")

    patient = await db.patients.find_one({"_id": ObjectId(data.patientId)})
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    # Determine attending dentist
    if data.dentistId and ObjectId.is_valid(data.dentistId):
        dentist_id = ObjectId(data.dentistId)
    else:
        dentist_id = ObjectId(user["id"])

    # Calculate final cost
    cost_dict = data.cost.model_dump() if data.cost else {
        "treatmentCost": 0.0, "discount": 0.0, "insuranceCovered": 0.0, "finalAmount": 0.0, "paymentStatus": "pending"
    }
    cost_dict["finalAmount"] = max(0.0, cost_dict["treatmentCost"] - cost_dict["discount"] - cost_dict["insuranceCovered"])

    clinic_id = user.get("clinicId")
    clinic_obj_id = ObjectId(clinic_id) if clinic_id and ObjectId.is_valid(clinic_id) else None
    appointment_obj_id = ObjectId(data.appointmentId) if data.appointmentId and ObjectId.is_valid(data.appointmentId) else None
    now = datetime.now(timezone.utc)

    treatment_doc = {
        "patientId": ObjectId(data.patientId),
        "dentistId": dentist_id,
        "appointmentId": appointment_obj_id,
        "clinicId": clinic_obj_id,
        "treatmentType": data.treatmentType,
        "diagnosis": data.diagnosis,
        "teeth": [t.model_dump() for t in data.teeth],
        "procedure": data.procedure.model_dump() if data.procedure else {},
        "prescriptions": [p.model_dump() for p in data.prescriptions],
        "cost": cost_dict,
        "status": data.status,
        "notes": data.notes or "",
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.treatments.insert_one(treatment_doc)
    treatment_doc["_id"] = result.inserted_id

    await log_audit_event(
        db=db,
        action="CREATE",
        entity="Treatment",
        entity_id=str(result.inserted_id),
        user=user,
        details={"treatmentType": data.treatmentType, "patientId": data.patientId},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(treatment_doc)}


async def update_treatment(
    db: AsyncDatabase,
    treatment_id: str,
    data: TreatmentUpdateSchema,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Updates treatment details."""
    if not ObjectId.is_valid(treatment_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")

    update_data = data.model_dump(exclude_unset=True)
    if "cost" in update_data and update_data["cost"]:
        cost = update_data["cost"]
        cost["finalAmount"] = max(0.0, cost.get("treatmentCost", 0) - cost.get("discount", 0) - cost.get("insuranceCovered", 0))

    update_data["updatedAt"] = datetime.now(timezone.utc)

    updated = await db.treatments.find_one_and_update(
        {"_id": ObjectId(treatment_id)},
        {"$set": update_data},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")

    await log_audit_event(
        db=db,
        action="UPDATE",
        entity="Treatment",
        entity_id=treatment_id,
        user=user,
        details={"treatmentType": updated.get("treatmentType")},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(updated)}


async def delete_treatment(
    db: AsyncDatabase,
    treatment_id: str,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Deletes a treatment record."""
    if not ObjectId.is_valid(treatment_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")

    res = await db.treatments.delete_one({"_id": ObjectId(treatment_id)})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")

    await log_audit_event(
        db=db,
        action="DELETE",
        entity="Treatment",
        entity_id=treatment_id,
        user=user,
        details={"treatmentId": treatment_id},
        ip_address=ip_address
    )

    return {"success": True, "data": {}}
