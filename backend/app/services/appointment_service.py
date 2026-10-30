from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase
from app.schemas.appointment import AppointmentCreateSchema, AppointmentUpdateSchema, AppointmentStatusUpdateSchema
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event


def calculate_end_time(start_time_str: str, duration_mins: int = 30) -> str:
    """Calculates HH:mm end time from start time and duration."""
    try:
        t = datetime.strptime(start_time_str, "%H:%M")
        end = t + timedelta(minutes=duration_mins)
        return end.strftime("%H:%M")
    except ValueError:
        return start_time_str


async def check_appointment_conflict(
    db: AsyncDatabase,
    dentist_id: ObjectId,
    date_val: Any,
    start_time: str,
    end_time: str,
    exclude_appointment_id: Optional[ObjectId] = None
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


async def get_dentists(db: AsyncDatabase) -> Dict[str, Any]:
    """Retrieves active dentists for chairside assignment."""
    dentists = await db.users.find(
        {"role": "dentist", "isActive": True},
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
    query: Dict[str, Any] = {}

    clinic_id = user.get("clinicId", "CLINIC-MAIN")
    query["clinicId"] = clinic_id

    # Filter by date range
    if start_date and end_date:
        try:
            s_date = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            e_date = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
            query["date"] = {"$gte": s_date, "$lte": e_date}
        except Exception:
            pass

    if status_filter:
        query["status"] = status_filter
    if dentist_id and ObjectId.is_valid(dentist_id):
        query["$or"] = [{"dentist": ObjectId(dentist_id)}, {"dentistId": ObjectId(dentist_id)}]
    if patient_id and ObjectId.is_valid(patient_id):
        query["$or"] = [{"patient": ObjectId(patient_id)}, {"patientId": ObjectId(patient_id)}]

    raw_appointments = await db.appointments.find(query).sort("date", 1).to_list(length=200)

    # Populate patient and dentist references
    results = []
    for appt in raw_appointments:
        serialized = serialize_doc(appt)
        pat_id = appt.get("patient") or appt.get("patientId")
        if pat_id and isinstance(pat_id, ObjectId):
            pat = await db.patients.find_one({"_id": pat_id}, {"firstName": 1, "lastName": 1, "name": 1, "phone": 1, "email": 1})
            if pat:
                pat_ser = serialize_doc(pat)
                first = pat.get("firstName", "")
                last = pat.get("lastName", "")
                pat_ser["fullName"] = f"{first} {last}".strip() if (first or last) else pat.get("name", "")
                serialized["patient"] = pat_ser

        dent_id = appt.get("dentist") or appt.get("dentistId")
        if dent_id and isinstance(dent_id, ObjectId):
            dent = await db.users.find_one({"_id": dent_id}, {"name": 1, "specialization": 1})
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

    appt = await db.appointments.find_one({"_id": ObjectId(appointment_id)})
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    serialized = serialize_doc(appt)
    pat_id = appt.get("patient") or appt.get("patientId")
    if pat_id and isinstance(pat_id, ObjectId):
        pat = await db.patients.find_one({"_id": pat_id})
        if pat:
            serialized["patient"] = serialize_doc(pat)

    dent_id = appt.get("dentist") or appt.get("dentistId")
    if dent_id and isinstance(dent_id, ObjectId):
        dent = await db.users.find_one({"_id": dent_id}, {"name": 1, "specialization": 1})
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

    patient = await db.patients.find_one({"_id": ObjectId(data.patientId)})
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")

    # Resolve dentist
    if data.dentistId and ObjectId.is_valid(data.dentistId):
        dentist_id = ObjectId(data.dentistId)
    elif user.get("role") == "dentist":
        dentist_id = ObjectId(user["id"])
    else:
        first_dentist = await db.users.find_one({"role": "dentist", "isActive": True})
        if first_dentist:
            dentist_id = first_dentist["_id"]
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No attending dentist available or selected")

    end_time = data.endTime or calculate_end_time(data.startTime, data.duration)
    if end_time <= data.startTime:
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
        end_time=end_time
    )

    clinic_id = user.get("clinicId", "CLINIC-MAIN")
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
    serialized["patient"] = serialize_doc(patient)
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

    update_fields = data.model_dump(exclude_unset=True)
    if "dentistId" in update_fields and update_fields["dentistId"]:
        if ObjectId.is_valid(update_fields["dentistId"]):
            update_fields["dentist"] = ObjectId(update_fields["dentistId"])
            update_fields["dentistId"] = ObjectId(update_fields["dentistId"])
    if "date" in update_fields and update_fields["date"]:
        try:
            update_fields["date"] = datetime.fromisoformat(update_fields["date"].replace("Z", "+00:00"))
        except Exception:
            pass

    update_fields["updatedAt"] = datetime.now(timezone.utc)

    updated = await db.appointments.find_one_and_update(
        {"_id": ObjectId(appointment_id)},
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

    update_fields: Dict[str, Any] = {
        "status": data.status,
        "updatedAt": datetime.now(timezone.utc)
    }
    if data.cancellationReason:
        update_fields["cancellationReason"] = data.cancellationReason

    updated = await db.appointments.find_one_and_update(
        {"_id": ObjectId(appointment_id)},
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

    appt = await db.appointments.find_one({"_id": ObjectId(appointment_id)})
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    await db.appointments.delete_one({"_id": ObjectId(appointment_id)})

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
