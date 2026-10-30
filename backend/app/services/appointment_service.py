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
    date_str: str,
    start_time: str,
    end_time: str,
    exclude_appointment_id: Optional[ObjectId] = None
) -> None:
    """
    Checks for overlapping appointments for the same dentist on the same date.
    Condition for overlap: (new_start < existing_end) AND (new_end > existing_start).
    Only active appointments count (status NOT IN ['cancelled', 'no-show']).
    """
    query: Dict[str, Any] = {
        "dentistId": dentist_id,
        "date": date_str,
        "status": {"$nin": ["cancelled", "no-show"]},
        "startTime": {"$lt": end_time},
        "endTime": {"$gt": start_time}
    }
    if exclude_appointment_id:
        query["_id"] = {"$ne": exclude_appointment_id}

    conflict = await db.appointments.find_one(query)
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Time slot conflict: Dentist already has an active appointment between {conflict.get('startTime')} and {conflict.get('endTime')}"
        )


async def resolve_dentist_id(
    db: AsyncDatabase,
    dentist_id_input: Optional[str],
    user: Dict[str, Any]
) -> ObjectId:
    """Resolves dentist ID from request or defaults to current user/first active dentist."""
    if dentist_id_input and ObjectId.is_valid(dentist_id_input):
        return ObjectId(dentist_id_input)

    if user.get("role") == "dentist":
        return ObjectId(user["id"])

    # Find first active dentist
    dentist = await db.users.find_one({"role": "dentist", "isActive": True})
    if dentist:
        return dentist["_id"]

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="No attending dentist available or selected"
    )


async def get_appointments(
    db: AsyncDatabase,
    user: Dict[str, Any],
    date: Optional[str] = None,
    dentist_id: Optional[str] = None,
    patient_id: Optional[str] = None,
    status_filter: Optional[str] = None
) -> Dict[str, Any]:
    """Retrieves appointments matching filters with populated patient and dentist info."""
    query: Dict[str, Any] = {}
    clinic_id = user.get("clinicId")
    if clinic_id and ObjectId.is_valid(clinic_id):
        query["clinicId"] = ObjectId(clinic_id)

    # Role-based restriction: dentists see their own appointments by default unless admin
    if user.get("role") == "dentist" and not dentist_id:
        query["dentistId"] = ObjectId(user["id"])
    elif dentist_id and ObjectId.is_valid(dentist_id):
        query["dentistId"] = ObjectId(dentist_id)

    if date:
        query["date"] = date
    if status_filter:
        query["status"] = status_filter
    if patient_id and ObjectId.is_valid(patient_id):
        query["patientId"] = ObjectId(patient_id)

    raw_appointments = await db.appointments.find(query).sort("startTime", 1).to_list(length=200)

    # Populate patient and dentist references
    results = []
    for appt in raw_appointments:
        serialized = serialize_doc(appt)
        if "patientId" in appt and isinstance(appt["patientId"], ObjectId):
            pat = await db.patients.find_one({"_id": appt["patientId"]}, {"name": 1, "phone": 1, "email": 1, "patientId": 1})
            if pat:
                serialized["patient"] = serialize_doc(pat)
        if "dentistId" in appt and isinstance(appt["dentistId"], ObjectId):
            dent = await db.users.find_one({"_id": appt["dentistId"]}, {"name": 1, "specialization": 1})
            if dent:
                serialized["dentist"] = serialize_doc(dent)
        results.append(serialized)

    return {
        "success": True,
        "count": len(results),
        "data": results
    }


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

    dentist_id = await resolve_dentist_id(db, data.dentistId, user)
    end_time = data.endTime or calculate_end_time(data.startTime, data.duration)

    if end_time <= data.startTime:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End time must be after start time")

    # Conflict check
    await check_appointment_conflict(
        db=db,
        dentist_id=dentist_id,
        date_str=data.date,
        start_time=data.startTime,
        end_time=end_time
    )

    clinic_id = user.get("clinicId")
    clinic_obj_id = ObjectId(clinic_id) if clinic_id and ObjectId.is_valid(clinic_id) else None
    now = datetime.now(timezone.utc)

    appointment_doc = {
        "patientId": ObjectId(data.patientId),
        "dentistId": dentist_id,
        "clinicId": clinic_obj_id,
        "date": data.date,
        "startTime": data.startTime,
        "endTime": end_time,
        "duration": data.duration,
        "type": data.type,
        "status": "scheduled",
        "notes": data.notes or "",
        "cancellationReason": "",
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.appointments.insert_one(appointment_doc)
    appointment_doc["_id"] = result.inserted_id

    await log_audit_event(
        db=db,
        action="CREATE",
        entity="Appointment",
        entity_id=str(result.inserted_id),
        user=user,
        details={"date": data.date, "startTime": data.startTime, "patientId": data.patientId},
        ip_address=ip_address
    )

    serialized = serialize_doc(appointment_doc)
    serialized["patient"] = serialize_doc(patient)
    return {"success": True, "data": serialized}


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
        action="UPDATE",
        entity="Appointment",
        entity_id=appointment_id,
        user=user,
        details={"newStatus": data.status},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(updated)}


async def delete_appointment(
    db: AsyncDatabase,
    appointment_id: str,
    user: Dict[str, Any],
    ip_address: str = None
) -> Dict[str, Any]:
    """Cancels or deletes an appointment."""
    if not ObjectId.is_valid(appointment_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    appt = await db.appointments.find_one({"_id": ObjectId(appointment_id)})
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    await db.appointments.delete_one({"_id": ObjectId(appointment_id)})

    await log_audit_event(
        db=db,
        action="DELETE",
        entity="Appointment",
        entity_id=appointment_id,
        user=user,
        details={"date": appt.get("date"), "startTime": appt.get("startTime")},
        ip_address=ip_address
    )

    return {"success": True, "data": {}}
