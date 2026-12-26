from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import re
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase
from app.schemas.patient import PatientCreateSchema, PatientUpdateSchema, MedicalHistorySchema
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event
from app.services.record_access import clinic_scope, patient_scope, clinical_patient_scope, get_linked_patient, is_same_record_id
from app.services.sequence_service import next_daily_identifier
from app.services.reference_lookup import reference_ids, load_reference_map


async def generate_patient_id(db: AsyncDatabase, clinic_id: str) -> str:
    """Generates a sequential human-readable identifier: PT-YYYYMMDD-XXXX."""
    today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    return await next_daily_identifier(db, db.patients, clinic_id, "patientNumber", "PT", today_str, "patient")


def build_clinic_filter(user: Dict[str, Any], base_filter: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Enforces multi-tenant clinic isolation."""
    return clinic_scope(user, base_filter)


DIRECTORY_FIELDS = {"_id", "id", "firstName", "lastName", "name", "patientNumber", "patientId", "phone", "email", "dateOfBirth", "gender", "status", "createdAt", "assignedDentist"}


def directory_record(patient: Dict[str, Any]) -> Dict[str, Any]:
    return {key: value for key, value in serialize_doc(patient).items() if key in DIRECTORY_FIELDS}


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
    limit = max(1, min(int(limit), 100))
    allowed_sort_fields = {"createdAt", "name", "patientNumber", "status", "email", "phone"}
    if sort_by not in allowed_sort_fields:
        sort_by = "createdAt"
    query: Dict[str, Any] = {}
    query = clinic_scope(user, query) if user.get("role") == "dentist" else patient_scope(user, query)

    if user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, user)
        if not linked_patient:
            return {"success": True, "count": 0, "total": 0, "pagination": {"page": page, "limit": limit, "totalPages": 1, "total": 0}, "data": []}
        query["_id"] = linked_patient["_id"]

    if status_filter:
        query["status"] = status_filter
    if search:
        search_regex = {"$regex": re.escape(search), "$options": "i"}
        query["$or"] = [
            {"firstName": search_regex},
            {"lastName": search_regex},
            {"name": search_regex},
            {"phone": search_regex},
            {"email": search_regex},
            {"patientNumber": search_regex},
            {"patientId": search_regex}
        ]

    total = await db.patients.count_documents(query)
    skip = (page - 1) * limit if limit > 0 else 0
    cursor = db.patients.find(query).sort(sort_by, sort_order)
    if limit > 0:
        cursor = cursor.skip(skip).limit(limit)

    patients_raw = await cursor.to_list(length=limit if limit > 0 else None)
    clinical_ids = set()
    if user.get("role") == "dentist" and patients_raw:
        scope = await clinical_patient_scope(db, user, {"_id": {"$in": [p["_id"] for p in patients_raw]}})
        visible = await db.patients.find(scope, {"_id": 1}).to_list(length=None)
        clinical_ids = {str(p["_id"]) for p in visible}
    serialized = []
    for p in patients_raw:
        if user.get("role") == "dentist":
            can_access = str(p["_id"]) in clinical_ids
            item = serialize_doc(p) if can_access else directory_record(p)
            item["canAccessClinical"] = can_access
        else:
            item = serialize_doc(p)
        if user.get("role") == "receptionist":
            for field in ("medicalHistory", "allergies", "bloodGroup", "medications", "chronicConditions"):
                item.pop(field, None)
        # Ensure fullName / name exists for UI
        first = p.get("firstName", "")
        last = p.get("lastName", "")
        item["fullName"] = f"{first} {last}".strip() if (first or last) else p.get("name", "")
        item["name"] = item["fullName"]
        if user.get("role") == "dentist":
            item["canViewProfile"] = item["canAccessClinical"] or p.get("assignedDentist") is None
        serialized.append(item)

    return {
        "success": True,
        "count": len(serialized),
        "total": total,
        "pagination": {
            "page": page,
            "limit": limit,
            "totalPages": (total + limit - 1) // limit if limit > 0 else 1,
            "total": total
        },
        "data": serialized
    }


async def get_patient_by_id(db: AsyncDatabase, patient_id: str, user: Dict[str, Any]) -> Dict[str, Any]:
    """Retrieves a single patient along with counts and stats."""
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    if user.get("role") == "dentist":
        patient = await db.patients.find_one(
            await clinical_patient_scope(db, user, {"_id": ObjectId(patient_id)})
        )
        if not patient:
            directory = await db.patients.find_one(clinic_scope(user, {"_id": ObjectId(patient_id)}))
            if not directory or directory.get("assignedDentist") is not None:
                raise HTTPException(status_code=404, detail="Patient not found")
            res = directory_record(directory)
            res["fullName"] = f"{directory.get('firstName', '')} {directory.get('lastName', '')}".strip() or directory.get("name", "")
            res["name"] = res["fullName"]
            res["canAccessClinical"] = False
            return {"success": True, "data": res}
    else:
        patient = await db.patients.find_one(await clinical_patient_scope(db, user, {"_id": ObjectId(patient_id)}))
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    if user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, user)
        if not linked_patient or not is_same_record_id(patient.get("_id"), linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    p_id = ObjectId(patient_id)
    related_query = clinic_scope(user, {"$or": [{"patient": p_id}, {"patientId": p_id}]})
    treatments_count = 0 if user.get("role") == "receptionist" else await db.treatments.count_documents(related_query)
    appointments_count = await db.appointments.count_documents(related_query)
    xrays_count = await db.xrays.count_documents(related_query)

    res = serialize_doc(patient)
    if user.get("role") == "dentist":
        res["canAccessClinical"] = True
    if user.get("role") == "receptionist":
        for field in ("medicalHistory", "allergies", "bloodGroup", "medications", "chronicConditions"):
            res.pop(field, None)
    first = patient.get("firstName", "")
    last = patient.get("lastName", "")
    res["fullName"] = f"{first} {last}".strip() if (first or last) else patient.get("name", "")
    res["name"] = res["fullName"]
    res["stats"] = {
        "treatments": treatments_count,
        "appointments": appointments_count,
        "xrays": xrays_count
    }
    return {"success": True, "data": res}


async def get_patient_history(
    db: AsyncDatabase,
    patient_id: str,
    user: Dict[str, Any],
    page: int = 1,
    limit: int = 50,
) -> Dict[str, Any]:
    """Retrieves treatment history, past appointments, and radiographs for a patient."""
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    patient = await db.patients.find_one(await clinical_patient_scope(db, user, {"_id": ObjectId(patient_id)}))
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    if user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, user)
        if not linked_patient or not is_same_record_id(patient.get("_id"), linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    p_id = ObjectId(patient_id)
    related_query = clinic_scope(user, {"$or": [{"patient": p_id}, {"patientId": p_id}]})
    skip = (page - 1) * limit
    treatments_total = 0 if user.get("role") == "receptionist" else await db.treatments.count_documents(related_query)
    appointments_total = await db.appointments.count_documents(related_query)
    xrays_total = 0 if user.get("role") == "receptionist" else await db.xrays.count_documents(related_query)
    treatments = [] if user.get("role") == "receptionist" else await db.treatments.find(related_query).sort("createdAt", -1).skip(skip).limit(limit).to_list(length=limit)
    appointments = await db.appointments.find(related_query).sort("date", -1).skip(skip).limit(limit).to_list(length=limit)
    xrays = [] if user.get("role") == "receptionist" else await db.xrays.find(related_query).sort("createdAt", -1).skip(skip).limit(limit).to_list(length=limit)

    # Populate dentist names once for the entire history page.
    dentist_ids = reference_ids([*treatments, *appointments], "dentist", "dentistId")
    dentists = await load_reference_map(db.users, dentist_ids, clinic_scope(user), {"name": 1, "specialization": 1})
    populated_treatments = []
    for t in treatments:
        doc = serialize_doc(t)
        dentist_id = t.get("dentist") or t.get("dentistId")
        if dentist_id and isinstance(dentist_id, ObjectId):
            dent = dentists.get(dentist_id)
            if dent:
                doc["dentist"] = serialize_doc(dent)
        populated_treatments.append(doc)

    populated_appointments = []
    for a in appointments:
        doc = serialize_doc(a)
        dentist_id = a.get("dentist") or a.get("dentistId")
        if dentist_id and isinstance(dentist_id, ObjectId):
            dent = dentists.get(dentist_id)
            if dent:
                doc["dentist"] = serialize_doc(dent)
        populated_appointments.append(doc)

    return {
        "success": True,
        "data": {
            "treatments": [] if user.get("role") == "receptionist" else populated_treatments,
            "appointments": populated_appointments,
            "xrays": [] if user.get("role") == "receptionist" else [serialize_doc(x) for x in xrays],
            "pagination": {
                "page": page,
                "limit": limit,
                "treatments": {"total": treatments_total, "totalPages": (treatments_total + limit - 1) // limit},
                "appointments": {"total": appointments_total, "totalPages": (appointments_total + limit - 1) // limit},
                "xrays": {"total": xrays_total, "totalPages": (xrays_total + limit - 1) // limit},
            },
        }
    }


async def create_patient(
    db: AsyncDatabase,
    data: PatientCreateSchema,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Creates a new patient record with auto-generated ID."""
    clinic_id = user.get("clinicId")
    if not clinic_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account is not assigned to a clinic")
    patient_id_seq = await generate_patient_id(db, str(clinic_id))
    now = datetime.now(timezone.utc)
    
    # Handle firstName & lastName or name
    raw_name = data.name.strip() if data.name else ""
    parts = raw_name.split(" ", 1)
    first_name = parts[0]
    last_name = parts[1] if len(parts) > 1 else ""

    dentist_obj_id = None
    if user.get("role") == "dentist":
        if not ObjectId.is_valid(user.get("id", "")):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account cannot be assigned to a patient record")
        dentist_obj_id = ObjectId(user["id"])
    elif data.assignedDentist:
        if not ObjectId.is_valid(data.assignedDentist):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid dentist ID")
        dentist = await db.users.find_one(clinic_scope(user, {"_id": ObjectId(data.assignedDentist), "role": "dentist", "isActive": True}))
        if not dentist:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dentist not found")
        dentist_obj_id = dentist["_id"]

    patient_doc = {
        "firstName": first_name,
        "lastName": last_name,
        "name": raw_name,
        "patientNumber": patient_id_seq,
        "patientId": patient_id_seq,
        "email": data.email or "",
        "phone": data.phone,
        "dateOfBirth": data.dateOfBirth,
        "gender": data.gender,
        "address": data.address.model_dump() if data.address else {},
        "emergencyContact": data.emergencyContact.model_dump() if data.emergencyContact else {},
        "medicalHistory": data.medicalHistory.notes if data.medicalHistory and data.medicalHistory.notes else "",
        "allergies": data.medicalHistory.allergies if data.medicalHistory else [],
        "medications": data.medicalHistory.medications if data.medicalHistory else [],
        "chronicConditions": data.medicalHistory.chronicConditions if data.medicalHistory else [],
        "bloodGroup": data.medicalHistory.bloodGroup if data.medicalHistory else "",
        "registeredBy": ObjectId(user["id"]) if ObjectId.is_valid(user.get("id", "")) else None,
        "assignedDentist": dentist_obj_id,
        "clinicId": clinic_id,
        "status": data.status,
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.patients.insert_one(patient_doc)
    patient_doc["_id"] = result.inserted_id

    await log_audit_event(
        db=db,
        action="CREATE_PATIENT",
        entity="Patient",
        entity_id=str(result.inserted_id),
        user=user,
        details={"patientNumber": patient_id_seq, "name": raw_name},
        ip_address=ip_address
    )

    res = serialize_doc(patient_doc)
    res["fullName"] = raw_name
    return {"success": True, "data": res}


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

    query = await clinical_patient_scope(db, user, {"_id": ObjectId(patient_id)})
    patient = await db.patients.find_one(query)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    update_data = data.model_dump(exclude_unset=True)
    if user.get("role") == "receptionist":
        receptionist_fields = {"name", "email", "phone", "dateOfBirth", "gender", "address", "emergencyContact", "assignedDentist"}
        if set(update_data) - receptionist_fields:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Receptionists can update contact and demographic details only")
    if "assignedDentist" in update_data:
        if user.get("role") == "dentist":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Dentists cannot reassign patient records")
        dentist_id = update_data["assignedDentist"]
        if dentist_id in (None, ""):
            update_data["assignedDentist"] = None
        else:
            if not ObjectId.is_valid(dentist_id):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid dentist ID")
            dentist = await db.users.find_one(clinic_scope(user, {"_id": ObjectId(dentist_id), "role": "dentist", "isActive": True}))
            if not dentist:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dentist not found")
            update_data["assignedDentist"] = dentist["_id"]
    if "name" in update_data and update_data["name"]:
        raw_name = update_data["name"].strip()
        parts = raw_name.split(" ", 1)
        update_data["firstName"] = parts[0]
        update_data["lastName"] = parts[1] if len(parts) > 1 else ""

    medical_history = update_data.get("medicalHistory")
    if isinstance(medical_history, dict):
        update_data["allergies"] = medical_history.get("allergies", patient.get("allergies", []))
        update_data["medications"] = medical_history.get("medications", patient.get("medications", []))
        update_data["chronicConditions"] = medical_history.get("chronicConditions", patient.get("chronicConditions", []))
        update_data["bloodGroup"] = medical_history.get("bloodGroup", patient.get("bloodGroup", ""))
        update_data["medicalHistory"] = medical_history.get("notes", "")

    update_data["updatedAt"] = datetime.now(timezone.utc)

    updated = await db.patients.find_one_and_update(
        query,
        {"$set": update_data},
        return_document=True
    )

    await log_audit_event(
        db=db,
        action="UPDATE_PATIENT",
        entity="Patient",
        entity_id=patient_id,
        user=user,
        details={"updatedFields": list(update_data.keys())},
        ip_address=ip_address
    )

    res = serialize_doc(updated)
    first = updated.get("firstName", "")
    last = updated.get("lastName", "")
    res["fullName"] = f"{first} {last}".strip() if (first or last) else updated.get("name", "")
    return {"success": True, "data": res}


async def delete_patient(
    db: AsyncDatabase,
    patient_id: str,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Deletes a patient record."""
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    query = patient_scope(user, {"_id": ObjectId(patient_id)})
    patient = await db.patients.find_one(query)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    patient_ref = {"$or": [{"patient": patient["_id"]}, {"patientId": patient["_id"]}]}
    clinic_id = patient.get("clinicId")
    dependents = (
        (db.appointments, clinic_scope(user, patient_ref)),
        (db.treatments, clinic_scope(user, patient_ref)),
        (db.xrays, clinic_scope(user, patient_ref)),
        (db.invoices, clinic_scope(user, {"patientId": patient["_id"]})),
    )
    if any([await collection.count_documents(dependent_query) for collection, dependent_query in dependents]):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Patient has related clinical or billing records and cannot be deleted")

    await db.patients.delete_one(query)

    await log_audit_event(
        db=db,
        action="DELETE_PATIENT",
        entity="Patient",
        entity_id=patient_id,
        user=user,
        details={"patientNumber": patient.get("patientNumber")},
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

    query = await clinical_patient_scope(db, user, {"_id": ObjectId(patient_id)})
    updated = await db.patients.find_one_and_update(
        query,
        {"$set": {
            "allergies": data.allergies,
            "medications": data.medications,
            "chronicConditions": data.chronicConditions,
            "medicalHistory": data.notes or "",
            "bloodGroup": data.bloodGroup or "",
            "updatedAt": datetime.now(timezone.utc)
        }},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    await log_audit_event(
        db=db,
        action="UPDATE_PATIENT",
        entity="Patient",
        entity_id=patient_id,
        user=user,
        details={"action": "updateMedicalHistory"},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(updated)}


async def update_emergency_contact(db, patient_id, data, user, ip_address=None):
    """Save the patient's emergency contact details."""
    if not ObjectId.is_valid(patient_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    updated = await db.patients.find_one_and_update(
        await clinical_patient_scope(db, user, {"_id": ObjectId(patient_id)}),
        {"$set": {"emergencyContact": data.model_dump(), "updatedAt": datetime.now(timezone.utc)}},
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    await log_audit_event(
        db=db, action="UPDATE_PATIENT", entity="Patient", entity_id=patient_id,
        user=user, details={"action": "updateEmergencyContact"}, ip_address=ip_address,
    )
    return {"success": True, "data": serialize_doc(updated)}
