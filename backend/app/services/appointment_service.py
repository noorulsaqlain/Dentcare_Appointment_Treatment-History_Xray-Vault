from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase
from app.schemas.appointment import AppointmentCreateSchema, AppointmentUpdateSchema, AppointmentStatusUpdateSchema
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event
from app.services.record_access import clinic_scope, patient_scope, get_linked_patient, is_same_record_id
from app.domain.clinical_rules import calculate_end_time as calculate_clinical_end_time, can_transition_appointment, is_valid_time_range


def calculate_end_time(start_time_str: str, duration_mins: int = 30) -> str:
    """Calculates HH:mm end time from start time and duration."""
    return calculate_clinical_end_time(start_time_str, duration_mins)


async def check_appointment_conflict(
    db: AsyncDatabase,
    dentist_id: ObjectId,
    date_val: Any,
    start_time: str,
    end_time: str,
    exclude_appointment_id: Optional[ObjectId] = None,
    clinic_id: Optional[str] = None,
) -> None:
    """
    Checks for overlapping appointments for the same dentist on the same date.
    Condition for overlap: (new_start < existing_end) AND (new_end > existing_start).
    Only active appointments count (status IN ['scheduled', 'confirmed']).
    """
    # Normalize date comparison (matching day range)
    if isinstance(date_val, str):
        try:
            parsed = datetime.fromisoformat(date_val.replace("Z", "+00:00"))
            start_of_day = datetime(parsed.year, parsed.month, parsed.day)
            end_of_day = datetime(parsed.year, parsed.month, parsed.day, 23, 59, 59)
            date_query = {"$gte": start_of_day, "$lte": end_of_day}
        except Exception:
            date_query = date_val
    else:
        start_of_day = datetime(date_val.year, date_val.month, date_val.day)
        end_of_day = datetime(date_val.year, date_val.month, date_val.day, 23, 59, 59)
        date_query = {"$gte": start_of_day, "$lte": end_of_day}

    query: Dict[str, Any] = {
        "clinicId": clinic_id,
        "$or": [{"dentist": dentist_id}, {"dentistId": dentist_id}],
        "date": date_query,
        "status": {"$in": ["scheduled", "confirmed"]},
        "startTime": {"$lt": end_time},
        "endTime": {"$gt": start_time}
    }
    if exclude_appointment_id:
        query["_id"] = {"$ne": exclude_appointment_id}

    conflict = await db.appointments.find_one(query)
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Time conflict for this dentist at {start_time}"
        )


async def get_dentists(db: AsyncDatabase, user: Dict[str, Any]) -> Dict[str, Any]:
    """Retrieves active dentists for chairside assignment."""
    dentists = await db.users.find(
        clinic_scope(user, {"role": "dentist", "isActive": True}),
        {"name": 1, "email": 1, "specialization": 1, "phone": 1}
    ).to_list(length=100)
    serialized = [serialize_doc(d) for d in dentists]
    return {"success": True, "count": len(serialized), "data": serialized}


async def get_appointments(
    db: AsyncDatabase,
    user: Dict[str, Any],
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    dentist_id: Optional[str] = None,
    patient_id: Optional[str] = None,
    status_filter: Optional[str] = None
) -> Dict[str, Any]:
    """Retrieves appointments matching filters with populated patient and dentist info."""
    filters: List[Dict[str, Any]] = [clinic_scope(user)]

    if user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, user)
        if not linked_patient:
            return {"success": True, "count": 0, "data": []}
        if patient_id and not is_same_record_id(patient_id, linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
        filters.append({"$or": [{"patient": linked_patient["_id"]}, {"patientId": linked_patient["_id"]}]})
    elif user.get("role") == "dentist":
        if not ObjectId.is_valid(user.get("id", "")):
            return {"success": True, "count": 0, "data": []}
        filters.append({"$or": [{"dentist": ObjectId(user["id"])}, {"dentistId": ObjectId(user["id"])}]})

    # Filter by date range
    if start_date and end_date:
        try:
            s_date = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            e_date = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
            filters.append({"date": {"$gte": s_date, "$lte": e_date}})
        except Exception:
            pass

    if status_filter:
        filters.append({"status": status_filter})
    if dentist_id and ObjectId.is_valid(dentist_id):
        filters.append({"$or": [{"dentist": ObjectId(dentist_id)}, {"dentistId": ObjectId(dentist_id)}]})
    if patient_id and ObjectId.is_valid(patient_id) and user.get("role") != "patient":
        filters.append({"$or": [{"patient": ObjectId(patient_id)}, {"patientId": ObjectId(patient_id)}]})

    query: Dict[str, Any] = filters[0] if len(filters) == 1 else {"$and": filters}

    raw_appointments = await db.appointments.find(query).sort("date", 1).to_list(length=200)

    # Populate patient and dentist references
    results = []
    for appt in raw_appointments:
        serialized = serialize_doc(appt)
        pat_id = appt.get("patient") or appt.get("patientId")
        if pat_id and isinstance(pat_id, ObjectId):
            patient_projection = {"firstName": 1, "lastName": 1, "name": 1, "phone": 1, "email": 1}
            if user.get("role") == "administrator":
                patient_projection["allergies"] = 1
            pat = await db.patients.find_one(clinic_scope(user, {"_id": pat_id}), patient_projection)
            if pat:
                if user.get("role") == "dentist":
                    assigned_patient = await db.patients.find_one(
                        patient_scope(user, {"_id": pat_id}),
                        {**patient_projection, "allergies": 1},
                    )
                    if assigned_patient:
                        pat = assigned_patient
                pat_ser = serialize_doc(pat)
                first = pat.get("firstName", "")
                last = pat.get("lastName", "")
                pat_ser["fullName"] = f"{first} {last}".strip() if (first or last) else pat.get("name", "")
                serialized["patient"] = pat_ser

        dent_id = appt.get("dentist") or appt.get("dentistId")
        if dent_id and isinstance(dent_id, ObjectId):
            dent = await db.users.find_one(clinic_scope(user, {"_id": dent_id}), {"name": 1, "specialization": 1})
            if dent:
                serialized["dentist"] = serialize_doc(dent)
        results.append(serialized)

    return {
        "success": True,
        "count": len(results),
        "data": results
    }


async def get_appointment_by_id(db: AsyncDatabase, appointment_id: str, user: Dict[str, Any]) -> Dict[str, Any]:
    """Retrieves single appointment details."""
    if not ObjectId.is_valid(appointment_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    appt = await db.appointments.find_one(clinic_scope(user, {"_id": ObjectId(appointment_id)}))
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    if user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, user)
        appointment_patient_id = appt.get("patient") or appt.get("patientId")
        if not linked_patient or not is_same_record_id(appointment_patient_id, linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    elif user.get("role") == "dentist" and not is_same_record_id(appt.get("dentist") or appt.get("dentistId"), user.get("id")):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    serialized = serialize_doc(appt)
    pat_id = appt.get("patient") or appt.get("patientId")
    if pat_id and isinstance(pat_id, ObjectId):
        patient_projection = {"firstName": 1, "lastName": 1, "name": 1, "phone": 1, "email": 1}
        if user.get("role") == "administrator":
            patient_projection.update({"allergies": 1, "medicalHistory": 1, "bloodGroup": 1})
        pat = await db.patients.find_one(clinic_scope(user, {"_id": pat_id}), patient_projection)
        if pat and user.get("role") == "dentist":
            assigned_patient = await db.patients.find_one(
                patient_scope(user, {"_id": pat_id}),
                {**patient_projection, "allergies": 1, "medicalHistory": 1, "bloodGroup": 1},
            )
            if assigned_patient:
                pat = assigned_patient
        if pat:
            serialized["patient"] = serialize_doc(pat)

    dent_id = appt.get("dentist") or appt.get("dentistId")
    if dent_id and isinstance(dent_id, ObjectId):
        dent = await db.users.find_one(clinic_scope(user, {"_id": dent_id}), {"name": 1, "specialization": 1})
        if dent:
            serialized["dentist"] = serialize_doc(dent)

    return {"success": True, "data": serialized}


async def create_appointment(
    db: AsyncDatabase,
    data: AppointmentCreateSchema,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Creates a new appointment with race-safe conflict checks."""
    if not ObjectId.is_valid(data.patientId):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")

    clinic_id = user.get("clinicId")
    if not clinic_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account is not assigned to a clinic")
    patient = await db.patients.find_one(clinic_scope(user, {"_id": ObjectId(data.patientId)}))
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    # Resolve dentist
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
        first_dentist = await db.users.find_one(clinic_scope(user, {"role": "dentist", "isActive": True}))
        if first_dentist:
            dentist_id = first_dentist["_id"]
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No attending dentist available or selected")

    end_time = data.endTime or calculate_end_time(data.startTime, data.duration)
    if not is_valid_time_range(data.startTime, end_time):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End time must be after start time")

    # Parse date to datetime object
    try:
        parsed_date = datetime.fromisoformat(data.date.replace("Z", "+00:00"))
    except Exception:
        parsed_date = datetime.now(timezone.utc)

    # Conflict check
    await check_appointment_conflict(
        db=db,
        dentist_id=dentist_id,
        date_val=parsed_date,
        start_time=data.startTime,
        end_time=end_time,
        clinic_id=str(clinic_id),
    )

    now = datetime.now(timezone.utc)

    appointment_doc = {
        "patient": ObjectId(data.patientId),
        "patientId": ObjectId(data.patientId),
        "dentist": dentist_id,
        "dentistId": dentist_id,
        "date": parsed_date,
        "startTime": data.startTime,
        "endTime": end_time,
        "duration": data.duration,
        "type": data.type,
        "status": "scheduled",
        "notes": data.notes or "",
        "createdBy": ObjectId(user["id"]) if ObjectId.is_valid(user.get("id", "")) else None,
        "clinicId": clinic_id,
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.appointments.insert_one(appointment_doc)
    appointment_doc["_id"] = result.inserted_id

    await log_audit_event(
        db=db,
        action="CREATE_APPOINTMENT",
        entity="Appointment",
        entity_id=str(result.inserted_id),
        user=user,
        details={"date": data.date, "startTime": data.startTime},
        ip_address=ip_address
    )

    serialized = serialize_doc(appointment_doc)
    patient_summary = {key: patient.get(key) for key in ("_id", "firstName", "lastName", "name", "patientNumber", "phone", "email") if patient.get(key) is not None}
    serialized["patient"] = serialize_doc(patient_summary)
    return {"success": True, "data": serialized}


async def update_appointment(
    db: AsyncDatabase,
    appointment_id: str,
    data: AppointmentUpdateSchema,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Updates an appointment."""
    if not ObjectId.is_valid(appointment_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    existing = await db.appointments.find_one(clinic_scope(user, {"_id": ObjectId(appointment_id)}))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    if user.get("role") == "dentist" and not is_same_record_id(existing.get("dentist") or existing.get("dentistId"), user.get("id")):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    update_fields = data.model_dump(exclude_unset=True)
    if "dentistId" in update_fields and update_fields["dentistId"]:
        if not ObjectId.is_valid(update_fields["dentistId"]):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid dentist ID")
        dentist = await db.users.find_one(clinic_scope(user, {"_id": ObjectId(update_fields["dentistId"]), "role": "dentist", "isActive": True}))
        if not dentist:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dentist not found")
        if user.get("role") == "dentist" and not is_same_record_id(dentist["_id"], user.get("id")):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Dentists can only keep appointments on their own schedule")
        update_fields["dentist"] = dentist["_id"]
        update_fields["dentistId"] = dentist["_id"]
    if "date" in update_fields and update_fields["date"]:
        try:
            update_fields["date"] = datetime.fromisoformat(update_fields["date"].replace("Z", "+00:00"))
        except Exception:
            pass

    new_dentist = update_fields.get("dentistId") or existing.get("dentistId") or existing.get("dentist")
    if isinstance(new_dentist, str) and ObjectId.is_valid(new_dentist):
        new_dentist = ObjectId(new_dentist)
    new_date = update_fields.get("date", existing.get("date"))
    if isinstance(new_date, str):
        try:
            new_date = datetime.fromisoformat(new_date.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid appointment date")
    start_time = update_fields.get("startTime", existing.get("startTime"))
    end_time = update_fields.get("endTime") or calculate_end_time(start_time, update_fields.get("duration", existing.get("duration", 30)))
    if not is_valid_time_range(start_time, end_time):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End time must be after start time")
    if any(key in update_fields for key in ("date", "startTime", "endTime", "duration", "dentistId")):
        await check_appointment_conflict(
            db, new_dentist, new_date, start_time, end_time,
            exclude_appointment_id=ObjectId(appointment_id),
            clinic_id=str(user["clinicId"]),
        )
    update_fields.update({"endTime": end_time, "updatedAt": datetime.now(timezone.utc)})

    updated = await db.appointments.find_one_and_update(
        clinic_scope(user, {"_id": ObjectId(appointment_id)}),
        {"$set": update_fields},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    await log_audit_event(
        db=db,
        action="UPDATE_APPOINTMENT",
        entity="Appointment",
        entity_id=appointment_id,
        user=user,
        details={"updated": list(update_fields.keys())},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(updated)}


async def update_appointment_status(
    db: AsyncDatabase,
    appointment_id: str,
    data: AppointmentStatusUpdateSchema,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Updates appointment status and releases the slot if cancelled."""
    if not ObjectId.is_valid(appointment_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    existing = await db.appointments.find_one(clinic_scope(user, {"_id": ObjectId(appointment_id)}))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    if user.get("role") == "dentist" and not is_same_record_id(existing.get("dentist") or existing.get("dentistId"), user.get("id")):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    current_status = existing.get("status", "scheduled")
    if not can_transition_appointment(current_status, data.status):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot move an appointment from {current_status} to {data.status}")

    update_fields: Dict[str, Any] = {
        "status": data.status,
        "updatedAt": datetime.now(timezone.utc)
    }
    if data.cancellationReason:
        update_fields["cancellationReason"] = data.cancellationReason

    updated = await db.appointments.find_one_and_update(
        clinic_scope(user, {"_id": ObjectId(appointment_id)}),
        {"$set": update_fields},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    await log_audit_event(
        db=db,
        action="UPDATE_APPOINTMENT_STATUS",
        entity="Appointment",
        entity_id=appointment_id,
        user=user,
        details={"status": data.status},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(updated)}


async def delete_appointment(
    db: AsyncDatabase,
    appointment_id: str,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Deletes an appointment."""
    if not ObjectId.is_valid(appointment_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    appt = await db.appointments.find_one(clinic_scope(user, {"_id": ObjectId(appointment_id)}))
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    if user.get("role") == "dentist" and not is_same_record_id(appt.get("dentist") or appt.get("dentistId"), user.get("id")):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    await db.appointments.delete_one(clinic_scope(user, {"_id": ObjectId(appointment_id)}))

    await log_audit_event(
        db=db,
        action="DELETE_APPOINTMENT",
        entity="Appointment",
        entity_id=appointment_id,
        user=user,
        details={"startTime": appt.get("startTime")},
        ip_address=ip_address
    )

    return {"success": True, "data": {}}
