from datetime import datetime, timezone
import asyncio
from typing import Dict, Any, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase
from app.schemas.treatment import TreatmentCreateSchema, TreatmentUpdateSchema
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event
from app.services.record_access import clinic_scope, patient_scope, clinical_patient_scope, get_linked_patient, is_same_record_id, record_id_values
from app.services.reference_lookup import reference_ids, load_reference_map
from app.domain.clinical_rules import are_valid_tooth_numbers, can_transition_treatment


async def get_treatments(
    db: AsyncDatabase,
    user: Dict[str, Any],
    patient_id: Optional[str] = None,
    dentist_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    page: int = 1,
    limit: int = 10
) -> Dict[str, Any]:
    """Retrieves paginated treatments with filter options."""
    limit = max(1, min(int(limit), 100))
    filters: List[Dict[str, Any]] = [clinic_scope(user)]

    if user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, user)
        if not linked_patient:
            return {"success": True, "count": 0, "total": 0, "pagination": {"page": page, "limit": limit, "totalPages": 1, "total": 0}, "data": []}
        if patient_id and not is_same_record_id(patient_id, linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment not found")
        patient_id = str(linked_patient["_id"])
    elif user.get("role") == "dentist":
        dentist_values = record_id_values(user.get("id"))
        if not dentist_values:
            return {"success": True, "count": 0, "pagination": {"page": page, "limit": limit, "totalPages": 1, "total": 0}, "data": []}
        filters.append({"$or": [{"dentist": {"$in": dentist_values}}, {"dentistId": {"$in": dentist_values}}]})

    if patient_id:
        if not ObjectId.is_valid(patient_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")
        filters.append({"$or": [{"patient": ObjectId(patient_id)}, {"patientId": ObjectId(patient_id)}]})
    if dentist_id:
        if not ObjectId.is_valid(dentist_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid dentist ID")
        filters.append({"$or": [{"dentist": ObjectId(dentist_id)}, {"dentistId": ObjectId(dentist_id)}]})
    if status_filter:
        if status_filter not in {"planned", "in-progress", "completed"}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid treatment status filter")
        filters.append({"status": status_filter})

    query: Dict[str, Any] = filters[0] if len(filters) == 1 else {"$and": filters}

    total = await db.treatments.count_documents(query)
    skip = (page - 1) * limit if limit > 0 else 0
    cursor = db.treatments.find(query).sort("createdAt", -1)
    if limit > 0:
        cursor = cursor.skip(skip).limit(limit)

    raw_treatments = await cursor.to_list(length=limit if limit > 0 else None)
    patients, dentists = await asyncio.gather(
        load_reference_map(db.patients, reference_ids(raw_treatments, "patient", "patientId"), clinic_scope(user), {"firstName": 1, "lastName": 1, "name": 1}),
        load_reference_map(db.users, reference_ids(raw_treatments, "dentist", "dentistId"), clinic_scope(user), {"name": 1, "specialization": 1}),
    )
    results = []
    for t in raw_treatments:
        serialized = serialize_doc(t)
        pat_id = t.get("patient") or t.get("patientId")
        if pat_id and isinstance(pat_id, ObjectId):
            pat = patients.get(pat_id)
            if pat:
                pat_ser = serialize_doc(pat)
                first = pat.get("firstName", "")
                last = pat.get("lastName", "")
                pat_ser["fullName"] = f"{first} {last}".strip() if (first or last) else pat.get("name", "")
                serialized["patient"] = pat_ser

        dent_id = t.get("dentist") or t.get("dentistId")
        if dent_id and isinstance(dent_id, ObjectId):
            dent = dentists.get(dent_id)
            if dent:
                serialized["dentist"] = serialize_doc(dent)
        results.append(serialized)

    return {
        "success": True,
        "count": len(results),
        "pagination": {
            "page": page,
            "limit": limit,
            "totalPages": (total + limit - 1) // limit if limit > 0 else 1,
            "total": total
        },
        "data": results
    }


async def get_patient_treatments(
    db: AsyncDatabase,
    patient_id: str,
    user: Dict[str, Any],
    page: int = 1,
    limit: int = 20,
) -> Dict[str, Any]:
    """Retrieves a paginated treatment history for a specific patient."""
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    patient = await db.patients.find_one(await clinical_patient_scope(db, user, {"_id": ObjectId(patient_id)}))
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    if user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, user)
        if not linked_patient or not is_same_record_id(patient_id, linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    return await get_treatments(db, user, patient_id=patient_id, page=page, limit=limit)


async def get_treatment_by_id(
    db: AsyncDatabase,
    treatment_id: str,
    user: Dict[str, Any]
) -> Dict[str, Any]:
    """Retrieves a single treatment with populated patient and dentist."""
    if not ObjectId.is_valid(treatment_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")

    t = await db.treatments.find_one(clinic_scope(user, {"_id": ObjectId(treatment_id)}))
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")

    if user.get("role") == "dentist":
        dentist_ref = t.get("dentist") or t.get("dentistId")
        patient_ref = t.get("patient") or t.get("patientId")
        assigned_patient = patient_ref and await db.patients.find_one(await clinical_patient_scope(db, user, {"_id": patient_ref}))
        if not is_same_record_id(dentist_ref, user.get("id")) and not assigned_patient:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")

    serialized = serialize_doc(t)
    pat_id = t.get("patient") or t.get("patientId")
    if pat_id and isinstance(pat_id, ObjectId):
        pat = await db.patients.find_one(clinic_scope(user, {"_id": pat_id}))
        if pat:
            serialized["patient"] = serialize_doc(pat)

    dent_id = t.get("dentist") or t.get("dentistId")
    if dent_id and isinstance(dent_id, ObjectId):
        dent = await db.users.find_one(clinic_scope(user, {"_id": dent_id}), {"name": 1, "specialization": 1})
        if dent:
            serialized["dentist"] = serialize_doc(dent)

    return {"success": True, "data": serialized}


async def create_treatment(
    db: AsyncDatabase,
    data: TreatmentCreateSchema,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Creates a treatment record with tooth numbering validation and cost calculation."""
    if not ObjectId.is_valid(data.patientId):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")

    clinic_id = user.get("clinicId")
    if not clinic_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account is not assigned to a clinic")
    patient = await db.patients.find_one(await clinical_patient_scope(db, user, {"_id": ObjectId(data.patientId)}))
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    # Determine attending dentist
    if user.get("role") == "dentist":
        dentist_id = ObjectId(user["id"])
    elif data.dentistId:
        if not ObjectId.is_valid(data.dentistId):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid dentist ID")
        dentist = await db.users.find_one(clinic_scope(user, {"_id": ObjectId(data.dentistId), "role": "dentist", "isActive": True}))
        if not dentist:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dentist not found")
        dentist_id = dentist["_id"]
    else:
        dentist = await db.users.find_one(clinic_scope(user, {"role": "dentist", "isActive": True}))
        if not dentist:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No attending dentist available or selected")
        dentist_id = dentist["_id"]

    # Calculate final cost
    cost_dict = data.cost.model_dump() if data.cost else {
        "treatmentCost": 0.0, "discount": 0.0, "insuranceCovered": 0.0, "finalAmount": 0.0, "paymentStatus": "pending"
    }
    cost_amount = cost_dict.get("finalAmount", 0.0) or cost_dict.get("treatmentCost", 0.0)

    if data.appointmentId and not ObjectId.is_valid(data.appointmentId):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid appointment ID")
    appointment_obj_id = ObjectId(data.appointmentId) if data.appointmentId else None
    if appointment_obj_id:
        appointment = await db.appointments.find_one(clinic_scope(user, {"_id": appointment_obj_id, "patientId": ObjectId(data.patientId)}))
        if not appointment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    now = datetime.now(timezone.utc)

    # Validate teeth numbers are in range 1-32
    teeth_numbers = [t.toothNumber for t in data.teeth] if data.teeth else []
    if not are_valid_tooth_numbers(teeth_numbers):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tooth numbers must be between 1 and 32")

    treatment_doc = {
        "patient": ObjectId(data.patientId),
        "patientId": ObjectId(data.patientId),
        "dentist": dentist_id,
        "dentistId": dentist_id,
        "appointment": appointment_obj_id,
        "appointmentId": appointment_obj_id,
        "clinicId": clinic_id,
        "treatmentType": data.treatmentType,
        "procedure": data.procedure.description if (data.procedure and data.procedure.description) else data.treatmentType,
        "description": data.procedure.notes if data.procedure else "",
        "diagnosis": data.diagnosis,
        "teethNumbers": teeth_numbers,
        "teeth": [t.model_dump() for t in data.teeth],
        "medications": [{"name": p.medication, "dosage": p.dosage, "duration": p.duration} for p in data.prescriptions],
        "prescriptions": [p.model_dump() for p in data.prescriptions],
        "cost": cost_amount,
        "costDetails": cost_dict,
        "status": data.status,
        "notes": data.notes or "",
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.treatments.insert_one(treatment_doc)
    treatment_doc["_id"] = result.inserted_id

    await log_audit_event(
        db=db,
        action="CREATE_TREATMENT",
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

    existing = await db.treatments.find_one(clinic_scope(user, {"_id": ObjectId(treatment_id)}))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")
    if user.get("role") == "dentist" and not is_same_record_id(existing.get("dentist") or existing.get("dentistId"), user.get("id")):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")

    update_data = data.model_dump(exclude_unset=True)
    # Store the same representation used by create_treatment. The edit form
    # submits nested procedure and cost objects.
    if isinstance(update_data.get("procedure"), dict):
        procedure = update_data.pop("procedure")
        update_data["procedure"] = procedure.get("description") or update_data.get("treatmentType") or existing.get("treatmentType", "")
        update_data["description"] = procedure.get("notes", "")
    if isinstance(update_data.get("cost"), dict):
        cost = update_data.pop("cost")
        total = cost.get("treatmentCost", 0)
        deductions = cost.get("discount", 0) + cost.get("insuranceCovered", 0)
        if deductions > total:
            raise HTTPException(status_code=400, detail="Discount and insurance cannot exceed the treatment cost")
        cost["finalAmount"] = total - deductions
        update_data["costDetails"] = cost
        update_data["cost"] = cost["finalAmount"]
    if isinstance(update_data.get("prescriptions"), list):
        update_data["medications"] = [
            {"name": p["medication"], "dosage": p["dosage"], "duration": p["duration"]}
            for p in update_data["prescriptions"]
        ]
    if "status" in update_data and update_data["status"] != existing.get("status"):
        if not can_transition_treatment(existing.get("status", "planned"), update_data["status"]):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot move a treatment from {existing.get('status')} to {update_data['status']}")
    if isinstance(update_data.get("teeth"), list):
        update_data["teethNumbers"] = [t["toothNumber"] for t in update_data["teeth"] if "toothNumber" in t]

    update_data["updatedAt"] = datetime.now(timezone.utc)

    updated = await db.treatments.find_one_and_update(
        clinic_scope(user, {"_id": ObjectId(treatment_id)}),
        {"$set": update_data},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")

    await log_audit_event(
        db=db,
        action="UPDATE_TREATMENT",
        entity="Treatment",
        entity_id=treatment_id,
        user=user,
        details={"treatmentId": treatment_id},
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

    res = await db.treatments.delete_one(clinic_scope(user, {"_id": ObjectId(treatment_id)}))
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Treatment record not found")

    await log_audit_event(
        db=db,
        action="DELETE_TREATMENT",
        entity="Treatment",
        entity_id=treatment_id,
        user=user,
        details={"treatmentId": treatment_id},
        ip_address=ip_address
    )

    return {"success": True, "data": {}}
