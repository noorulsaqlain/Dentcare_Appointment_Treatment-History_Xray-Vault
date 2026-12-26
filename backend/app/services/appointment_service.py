from datetime import datetime, timedelta, timezone
import asyncio
from typing import Dict, Any, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase
from app.schemas.appointment import AppointmentCreateSchema, AppointmentUpdateSchema, AppointmentStatusUpdateSchema
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event
from app.services.notification_service import notify_appointment_parties
from app.services.record_access import clinic_scope, patient_scope, clinical_patient_scope, get_linked_patient, is_same_record_id
from app.services.reference_lookup import reference_ids, load_reference_map
from app.services.appointment_conflicts import _clinic_timezone, _slot_fields, check_appointment_conflict
from app.domain.clinical_rules import calculate_end_time as calculate_clinical_end_time, can_transition_appointment, is_valid_time_range

ACTIVE_SLOT_STATUSES = {"scheduled", "confirmed"}
APPOINTMENT_STATUSES = {"scheduled", "confirmed", "in-progress", "completed", "cancelled", "no-show"}
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def _clinic_date(value: str) -> datetime:
    try:
        parsed = value if isinstance(value, datetime) else datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        raise HTTPException(status_code=400, detail="Invalid appointment date") from None
    if parsed.tzinfo:
        parsed = parsed.astimezone(_clinic_timezone())
    return parsed


async def _schedule_for_date(db: AsyncDatabase, user: Dict[str, Any], day: datetime, dentist: Optional[dict] = None):
    clinic = await db.clinics.find_one({"_id": str(user.get("clinicId"))}) or {}
    hours = clinic.get("weeklyHours") or {
        "monday": {"open": "10:00", "close": "18:00"}, "tuesday": {"open": "10:00", "close": "18:00"},
        "wednesday": {"open": "10:00", "close": "18:00"}, "thursday": {"open": "10:00", "close": "18:00"},
        "friday": {"open": "10:00", "close": "18:00"}, "saturday": {"open": "10:00", "close": "18:00"},
        "sunday": {"closed": True},
    }
    date_text = day.date().isoformat()
    holiday = next((item for item in clinic.get("holidays", []) if item.get("date") == date_text), None)
    if holiday:
        return None, f"The clinic is closed for {holiday.get('name', 'a holiday')}"
    clinic_hours = hours.get(WEEKDAYS[day.weekday()], {"closed": True})
    if clinic_hours.get("closed"):
        return None, "The clinic is closed on this date"
    open_time, close_time = clinic_hours.get("open", "10:00"), clinic_hours.get("close", "18:00")
    doctor_hours = (dentist or {}).get("availability", {}).get(WEEKDAYS[day.weekday()])
    if doctor_hours is not None:
        if doctor_hours.get("closed"):
            return None, "The selected dentist is unavailable on this date"
        open_time = max(open_time, doctor_hours.get("open", open_time))
        close_time = min(close_time, doctor_hours.get("close", close_time))
    if close_time <= open_time:
        return None, "The selected dentist has no availability on this date"
    return {"open": open_time, "close": close_time}, None


async def _validate_clinic_slot(db, user, dentist, day, start_time, end_time):
    local_day = _clinic_date(day) if isinstance(day, str) else day
    now_local = datetime.now(_clinic_timezone())
    if local_day.date() < now_local.date():
        raise HTTPException(status_code=400, detail="Appointments cannot be booked in the past")
    schedule, reason = await _schedule_for_date(db, user, local_day, dentist)
    if not schedule:
        raise HTTPException(status_code=400, detail=reason)
    if start_time < schedule["open"] or end_time > schedule["close"]:
        raise HTTPException(status_code=400, detail=f"Choose a time during clinic hours ({schedule['open']}–{schedule['close']})")
    local_start = datetime.combine(local_day.date(), datetime.strptime(start_time, "%H:%M").time(), tzinfo=_clinic_timezone())
    if local_start <= now_local:
        raise HTTPException(status_code=400, detail="Appointments cannot be booked in the past")


def calculate_end_time(start_time_str: str, duration_mins: int = 30) -> str:
    """Calculates HH:mm end time from start time and duration."""
    return calculate_clinical_end_time(start_time_str, duration_mins)


async def get_dentists(db: AsyncDatabase, user: Dict[str, Any], page: int = 1, limit: int = 100) -> Dict[str, Any]:
    """Retrieves active dentists for chairside assignment."""
    query = clinic_scope(user, {"role": "dentist", "isActive": True})
    limit = max(1, min(int(limit), 100))
    total = await db.users.count_documents(query)
    dentists = await db.users.find(
        query,
        {"name": 1, "email": 1, "specialization": 1, "phone": 1}
    ).sort("name", 1).skip((page - 1) * limit).limit(limit).to_list(length=limit)
    serialized = [serialize_doc(d) for d in dentists]
    return {
        "success": True,
        "count": len(serialized),
        "pagination": {"page": page, "limit": limit, "total": total, "totalPages": (total + limit - 1) // limit},
        "data": serialized,
    }


async def get_available_slots(db: AsyncDatabase, user: Dict[str, Any], date_value: str, dentist_id: Optional[str], duration: int):
    day = _clinic_date(date_value)
    if day.date() < datetime.now(_clinic_timezone()).date():
        return {"success": True, "data": []}
    if dentist_id:
        if not ObjectId.is_valid(dentist_id):
            raise HTTPException(status_code=400, detail="Invalid dentist ID")
        dentists = await db.users.find(clinic_scope(user, {"_id": ObjectId(dentist_id), "role": "dentist", "isActive": True})).to_list(length=1)
    elif user.get("role") == "dentist":
        dentists = await db.users.find(clinic_scope(user, {"_id": ObjectId(user["id"]), "role": "dentist", "isActive": True})).to_list(length=1)
    else:
        dentists = await db.users.find(clinic_scope(user, {"role": "dentist", "isActive": True})).sort("name", 1).to_list(length=100)
    date_start = datetime.combine(day.date(), datetime.min.time(), tzinfo=day.tzinfo)
    date_end = date_start + timedelta(days=1)
    busy = await db.appointments.find(clinic_scope(user, {"status": {"$in": list(ACTIVE_SLOT_STATUSES)},
                                       "date": {"$gte": date_start, "$lt": date_end}})).to_list(length=1000)
    now = datetime.now(_clinic_timezone())
    results = []
    for dentist in dentists:
        schedule, _ = await _schedule_for_date(db, user, day, dentist)
        slots = []
        if schedule:
            cursor = datetime.combine(day.date(), datetime.strptime(schedule["open"], "%H:%M").time())
            close = datetime.combine(day.date(), datetime.strptime(schedule["close"], "%H:%M").time())
            while cursor + timedelta(minutes=duration) <= close:
                start = cursor.strftime("%H:%M")
                end = (cursor + timedelta(minutes=duration)).strftime("%H:%M")
                local_start = cursor.replace(tzinfo=_clinic_timezone())
                conflicts = any(is_same_record_id(row.get("dentist") or row.get("dentistId"), dentist["_id"])
                                and start < row.get("endTime", "00:00") and end > row.get("startTime", "23:59") for row in busy)
                if not conflicts and local_start > now:
                    slots.append({"startTime": start, "endTime": end})
                cursor += timedelta(minutes=30)
        if slots:
            results.append({"dentist": serialize_doc({"_id": dentist["_id"], "name": dentist.get("name"), "specialization": dentist.get("specialization")}), "slots": slots})
    return {"success": True, "date": day.date().isoformat(), "duration": duration, "data": results}


async def get_appointments(
    db: AsyncDatabase,
    user: Dict[str, Any],
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    dentist_id: Optional[str] = None,
    patient_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
) -> Dict[str, Any]:
    """Retrieves appointments matching filters with populated patient and dentist info."""
    filters: List[Dict[str, Any]] = [clinic_scope(user)]

    if user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, user)
        if not linked_patient:
            return {"success": True, "count": 0, "pagination": {"page": page, "limit": limit, "total": 0, "totalPages": 0}, "data": []}
        if patient_id and not is_same_record_id(patient_id, linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
        filters.append({"$or": [{"patient": linked_patient["_id"]}, {"patientId": linked_patient["_id"]}]})
    elif user.get("role") == "dentist":
        if not ObjectId.is_valid(user.get("id", "")):
            return {"success": True, "count": 0, "pagination": {"page": page, "limit": limit, "total": 0, "totalPages": 0}, "data": []}
        filters.append({"$or": [{"dentist": ObjectId(user["id"])}, {"dentistId": ObjectId(user["id"])}]})

    # Filter by date range
    date_query: Dict[str, datetime] = {}
    try:
        if start_date:
            start_value = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            date_query["$gte"] = start_value.replace(tzinfo=timezone.utc) if start_value.tzinfo is None else start_value
        if end_date:
            parsed_end = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
            if len(end_date) == 10:
                parsed_end = parsed_end.replace(hour=23, minute=59, second=59, microsecond=999999)
            date_query["$lte"] = parsed_end.replace(tzinfo=timezone.utc) if parsed_end.tzinfo is None else parsed_end
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid appointment date filter") from None
    if date_query:
        if "$gte" in date_query and "$lte" in date_query and date_query["$gte"] > date_query["$lte"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Start date must be before end date")
        filters.append({"date": date_query})

    if status_filter:
        if status_filter not in APPOINTMENT_STATUSES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid appointment status filter")
        filters.append({"status": status_filter})
    if dentist_id:
        if not ObjectId.is_valid(dentist_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid dentist ID")
        filters.append({"$or": [{"dentist": ObjectId(dentist_id)}, {"dentistId": ObjectId(dentist_id)}]})
    if patient_id and user.get("role") != "patient":
        if not ObjectId.is_valid(patient_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid patient ID")
        filters.append({"$or": [{"patient": ObjectId(patient_id)}, {"patientId": ObjectId(patient_id)}]})

    query: Dict[str, Any] = filters[0] if len(filters) == 1 else {"$and": filters}

    limit = max(1, min(int(limit), 100))
    total = await db.appointments.count_documents(query)
    raw_appointments = await db.appointments.find(query).sort([("date", 1), ("startTime", 1)]).skip((page - 1) * limit).limit(limit).to_list(length=limit)

    # Fetch each related collection once for the whole page.
    patient_ids = reference_ids(raw_appointments, "patient", "patientId")
    dentist_ids = reference_ids(raw_appointments, "dentist", "dentistId")
    patient_projection = {"firstName": 1, "lastName": 1, "name": 1, "phone": 1, "email": 1}
    if user.get("role") == "administrator":
        patient_projection["allergies"] = 1
    patients, dentists = await asyncio.gather(
        load_reference_map(db.patients, patient_ids, clinic_scope(user), patient_projection),
        load_reference_map(db.users, dentist_ids, clinic_scope(user), {"name": 1, "specialization": 1}),
    )
    if user.get("role") == "dentist":
        assigned = await load_reference_map(db.patients, patient_ids, await clinical_patient_scope(db, user), {**patient_projection, "allergies": 1})
        patients.update(assigned)
    results = []
    for appt in raw_appointments:
        serialized = serialize_doc(appt)
        pat_id = appt.get("patient") or appt.get("patientId")
        if pat_id and isinstance(pat_id, ObjectId):
            pat = patients.get(pat_id)
            if pat:
                pat_ser = serialize_doc(pat)
                first = pat.get("firstName", "")
                last = pat.get("lastName", "")
                pat_ser["fullName"] = f"{first} {last}".strip() if (first or last) else pat.get("name", "")
                serialized["patient"] = pat_ser

        dent_id = appt.get("dentist") or appt.get("dentistId")
        if dent_id and isinstance(dent_id, ObjectId):
            dent = dentists.get(dent_id)
            if dent:
                serialized["dentist"] = serialize_doc(dent)
        results.append(serialized)

    return {
        "success": True,
        "count": len(results),
        "pagination": {"page": page, "limit": limit, "total": total, "totalPages": (total + limit - 1) // limit},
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
                await clinical_patient_scope(db, user, {"_id": pat_id}),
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

    duration = data.duration
    service = None
    if data.serviceId:
        if not ObjectId.is_valid(data.serviceId):
            raise HTTPException(status_code=400, detail="Invalid service ID")
        service = await db.services.find_one(clinic_scope(user, {"_id": ObjectId(data.serviceId), "isActive": True}))
        if not service:
            raise HTTPException(status_code=404, detail="Service not found")
        duration = int(service.get("durationMinutes", duration))
    end_time = calculate_end_time(data.startTime, duration) if service else (data.endTime or calculate_end_time(data.startTime, duration))
    if not is_valid_time_range(data.startTime, end_time):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End time must be after start time")

    # Parse date to datetime object
    try:
        parsed_date = datetime.fromisoformat(data.date.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid appointment date") from None

    await _validate_clinic_slot(db, user, dentist, parsed_date, data.startTime, end_time)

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
        "duration": duration,
        "type": data.type,
        "serviceId": service.get("_id") if service else None,
        "serviceName": service.get("name") if service else None,
        "servicePrice": service.get("price") if service else None,
        "status": "scheduled",
        "notes": data.notes or "",
        "createdBy": ObjectId(user["id"]) if ObjectId.is_valid(user.get("id", "")) else None,
        "clinicId": clinic_id,
        **_slot_fields(dentist_id, parsed_date, data.startTime, end_time, True),
        "createdAt": now,
        "updatedAt": now
    }

    try:
        result = await db.appointments.insert_one(appointment_doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This dentist already has an appointment during that time") from None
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
    await notify_appointment_parties(db, appointment_doc, patient, "Appointment requested", f"Your appointment request for {parsed_date.date().isoformat()} at {data.startTime} is scheduled.")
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
    if not isinstance(new_dentist, ObjectId):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Appointment must have a valid dentist")
    dentist_profile = await db.users.find_one(clinic_scope(user, {"_id": new_dentist, "role": "dentist", "isActive": True}))
    if not dentist_profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dentist not found")
    new_date = update_fields.get("date", existing.get("date"))
    if isinstance(new_date, str):
        try:
            new_date = datetime.fromisoformat(new_date.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid appointment date")
    start_time = update_fields.get("startTime", existing.get("startTime"))
    service = None
    if update_fields.get("serviceId"):
        if not ObjectId.is_valid(update_fields["serviceId"]):
            raise HTTPException(status_code=400, detail="Invalid service ID")
        service = await db.services.find_one(clinic_scope(user, {"_id": ObjectId(update_fields["serviceId"]), "isActive": True}))
        if not service:
            raise HTTPException(status_code=404, detail="Service not found")
        update_fields.update({"serviceId": service["_id"], "serviceName": service.get("name"), "servicePrice": service.get("price"), "duration": int(service.get("durationMinutes", 30))})
    effective_duration = update_fields.get("duration", existing.get("duration", 30))
    end_time = calculate_end_time(start_time, effective_duration) if service else (update_fields.get("endTime") or calculate_end_time(start_time, effective_duration))
    if not is_valid_time_range(start_time, end_time):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End time must be after start time")
    if any(key in update_fields for key in ("date", "startTime", "endTime", "duration", "dentistId")):
        await _validate_clinic_slot(db, user, dentist_profile, new_date, start_time, end_time)
    if any(key in update_fields for key in ("date", "startTime", "endTime", "duration", "dentistId")):
        await check_appointment_conflict(
            db, new_dentist, new_date, start_time, end_time,
            exclude_appointment_id=ObjectId(appointment_id),
            clinic_id=str(user["clinicId"]),
        )
    resulting_status = update_fields.get("status", existing.get("status", "scheduled"))
    update_fields.update(_slot_fields(new_dentist, new_date, start_time, end_time, resulting_status in ACTIVE_SLOT_STATUSES))
    update_fields.update({"endTime": end_time, "updatedAt": datetime.now(timezone.utc)})

    try:
        updated = await db.appointments.find_one_and_update(
            clinic_scope(user, {"_id": ObjectId(appointment_id)}),
            {"$set": update_fields},
            return_document=True
        )
    except DuplicateKeyError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This dentist already has an appointment during that time") from None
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

    patient_id = existing.get("patient") or existing.get("patientId")
    patient = await db.patients.find_one(clinic_scope(user, {"_id": patient_id})) if patient_id else None
    if patient and any(key in update_fields for key in ("date", "startTime", "endTime", "dentistId")):
        await notify_appointment_parties(db, updated, patient, "Appointment updated", f"Your appointment is now scheduled for {new_date.date().isoformat()} at {start_time}.")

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
        "slotActive": data.status in ACTIVE_SLOT_STATUSES,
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

    patient_id = existing.get("patient") or existing.get("patientId")
    patient = await db.patients.find_one(clinic_scope(user, {"_id": patient_id})) if patient_id else None
    if patient:
        await notify_appointment_parties(db, updated, patient, "Appointment status updated", f"Your appointment status is now {data.status.replace('-', ' ')}.")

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
