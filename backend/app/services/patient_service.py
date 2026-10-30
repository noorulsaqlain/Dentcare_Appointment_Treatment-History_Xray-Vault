from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import re
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase
from app.schemas.patient import PatientCreateSchema, PatientUpdateSchema, MedicalHistorySchema
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event


async def generate_patient_id(db: AsyncDatabase) -> str:
    """Generates a sequential human-readable identifier: PT-YYYYMMDD-XXXX."""
    today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    prefix = f"PT-{today_str}-"
    
    # Find latest patient for today matching prefix
    latest = await db.patients.find_one(
        {"patientId": {"$regex": f"^{prefix}"}},
        sort=[("patientId", -1)]
    )
    if latest and "patientId" in latest:
        try:
            seq_part = latest["patientId"].split("-")[-1]
            next_num = int(seq_part) + 1
        except Exception:
            next_num = 1
    else:
        next_num = 1

    return f"{prefix}{next_num:04d}"


def build_clinic_filter(user: Dict[str, Any], base_filter: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Enforces multi-tenant clinic isolation."""
    query = base_filter.copy() if base_filter else {}
    clinic_id = user.get("clinicId")
    if clinic_id and ObjectId.is_valid(clinic_id):
        query["clinicId"] = ObjectId(clinic_id)
    return query


async def get_patients(
    db: AsyncDatabase,
    user: Dict[str, Any],
    search: Optional[str] = None,
    status_filter: Optional[str] = None,
    sort_by: str = "createdAt",
    sort_order: int = -1,
    page: int = 1,
    limit: int = 10
) -> Dict[str, Any]:
    """Retrieves paginated and filtered patients."""
    query: Dict[str, Any] = {}
    query = build_clinic_filter(user, query)

    if status_filter:
        query["status"] = status_filter
    if search:
        search_regex = {"$regex": re.escape(search), "$options": "i"}
        query["$or"] = [
            {"name": search_regex},
            {"phone": search_regex},
            {"email": search_regex},
            {"patientId": search_regex}
        ]

    total = await db.patients.count_documents(query)
    skip = (page - 1) * limit if limit > 0 else 0
    cursor = db.patients.find(query).sort(sort_by, sort_order)
    if limit > 0:
        cursor = cursor.skip(skip).limit(limit)

    patients_raw = await cursor.to_list(length=limit if limit > 0 else None)
    serialized = [serialize_doc(p) for p in patients_raw]
    return {
        "success": True,
        "count": len(serialized),
        "total": total,
        "pagination": {
            "page": page,
            "limit": limit,
            "pages": (total + limit - 1) // limit if limit > 0 else 1
        },
        "data": serialized
    }


async def get_patient_by_id(db: AsyncDatabase, patient_id: str, user: Dict[str, Any]) -> Dict[str, Any]:
    """Retrieves a single patient along with appointments and treatments."""
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    query = build_clinic_filter(user, {"_id": ObjectId(patient_id)})
    patient = await db.patients.find_one(query)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    # Fetch associated treatments and appointments
    treatments = await db.treatments.find({"patientId": ObjectId(patient_id)}).sort("createdAt", -1).to_list(length=50)
    appointments = await db.appointments.find({"patientId": ObjectId(patient_id)}).sort("date", -1).to_list(length=50)

    res = serialize_doc(patient)
    res["treatments"] = [serialize_doc(t) for t in treatments]
    res["appointments"] = [serialize_doc(a) for a in appointments]
    return {"success": True, "data": res}


async def create_patient(
    db: AsyncDatabase,
    data: PatientCreateSchema,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Creates a new patient record with auto-generated ID."""
    patient_id_seq = await generate_patient_id(db)
    now = datetime.now(timezone.utc)
    
    clinic_id = user.get("clinicId")
    clinic_obj_id = ObjectId(clinic_id) if clinic_id and ObjectId.is_valid(clinic_id) else None
    dentist_obj_id = ObjectId(data.assignedDentist) if data.assignedDentist and ObjectId.is_valid(data.assignedDentist) else None

    patient_doc = {
        "patientId": patient_id_seq,
        "name": data.name,
        "email": data.email or "",
        "phone": data.phone,
        "dateOfBirth": data.dateOfBirth,
        "gender": data.gender,
        "address": data.address.model_dump() if data.address else {},
        "emergencyContact": data.emergencyContact.model_dump() if data.emergencyContact else {},
        "medicalHistory": data.medicalHistory.model_dump() if data.medicalHistory else {
            "allergies": [], "medications": [], "chronicConditions": [], "bloodGroup": "", "notes": ""
        },
        "assignedDentist": dentist_obj_id,
        "clinicId": clinic_obj_id,
        "status": data.status,
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.patients.insert_one(patient_doc)
    patient_doc["_id"] = result.inserted_id

    await log_audit_event(
        db=db,
        action="CREATE",
        entity="Patient",
        entity_id=str(result.inserted_id),
        user=user,
        details={"patientId": patient_id_seq, "name": data.name},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(patient_doc)}


async def update_patient(
    db: AsyncDatabase,
    patient_id: str,
    data: PatientUpdateSchema,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Updates an existing patient record."""
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    query = build_clinic_filter(user, {"_id": ObjectId(patient_id)})
    patient = await db.patients.find_one(query)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    update_data = data.model_dump(exclude_unset=True)
    if "assignedDentist" in update_data and update_data["assignedDentist"]:
        if ObjectId.is_valid(update_data["assignedDentist"]):
            update_data["assignedDentist"] = ObjectId(update_data["assignedDentist"])
        else:
            del update_data["assignedDentist"]
    
    update_data["updatedAt"] = datetime.now(timezone.utc)

    updated = await db.patients.find_one_and_update(
        {"_id": ObjectId(patient_id)},
        {"$set": update_data},
        return_document=True
    )

    await log_audit_event(
        db=db,
        action="UPDATE",
        entity="Patient",
        entity_id=patient_id,
        user=user,
        details={"updatedFields": list(update_data.keys())},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(updated)}


async def delete_patient(
    db: AsyncDatabase,
    patient_id: str,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Deletes or archives a patient record."""
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    query = build_clinic_filter(user, {"_id": ObjectId(patient_id)})
    patient = await db.patients.find_one(query)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    await db.patients.delete_one({"_id": ObjectId(patient_id)})

    await log_audit_event(
        db=db,
        action="DELETE",
        entity="Patient",
        entity_id=patient_id,
        user=user,
        details={"patientId": patient.get("patientId"), "name": patient.get("name")},
        ip_address=ip_address
    )

    return {"success": True, "data": {}}


async def update_medical_history(
    db: AsyncDatabase,
    patient_id: str,
    data: MedicalHistorySchema,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Updates only medical history of a patient."""
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    query = build_clinic_filter(user, {"_id": ObjectId(patient_id)})
    updated = await db.patients.find_one_and_update(
        query,
        {"$set": {"medicalHistory": data.model_dump(), "updatedAt": datetime.now(timezone.utc)}},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    await log_audit_event(
        db=db,
        action="UPDATE",
        entity="Patient",
        entity_id=patient_id,
        user=user,
        details={"action": "updateMedicalHistory"},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(updated)}
