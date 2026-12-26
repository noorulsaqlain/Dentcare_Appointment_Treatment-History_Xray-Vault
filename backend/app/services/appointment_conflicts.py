"""Database conflict checks and unique slot keys for appointment writes."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import settings


def _clinic_timezone():
    timezone_name = settings.CLINIC_TIMEZONE.strip() or "Asia/Karachi"
    if timezone_name.upper() == "UTC":
        return timezone.utc
    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        # Windows Python installations may not ship the IANA timezone database.
        if timezone_name == "Asia/Karachi":
            return timezone(timedelta(hours=5))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Clinic timezone data is unavailable") from None


async def check_appointment_conflict(
    db: AsyncDatabase,
    dentist_id: ObjectId,
    date_val: Any,
    start_time: str,
    end_time: str,
    exclude_appointment_id: Optional[ObjectId] = None,
    clinic_id: Optional[str] = None,
) -> None:
    """Reject overlapping active appointments for the same clinic and dentist."""
    try:
        parsed = datetime.fromisoformat(date_val.replace("Z", "+00:00")) if isinstance(date_val, str) else date_val
        start_of_day = datetime(parsed.year, parsed.month, parsed.day, tzinfo=parsed.tzinfo)
        end_of_day = datetime(parsed.year, parsed.month, parsed.day, 23, 59, 59, 999999, tzinfo=parsed.tzinfo)
        if parsed.tzinfo:
            start_of_day = start_of_day.astimezone(timezone.utc)
            end_of_day = end_of_day.astimezone(timezone.utc)
        date_query = {"$gte": start_of_day, "$lte": end_of_day}
    except (AttributeError, TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid appointment date") from None

    clinic_values = [clinic_id]
    if ObjectId.is_valid(str(clinic_id)):
        clinic_values.append(ObjectId(str(clinic_id)))
    query: Dict[str, Any] = {
        "clinicId": {"$in": clinic_values},
        "$or": [{"dentist": dentist_id}, {"dentistId": dentist_id}],
        "date": date_query,
        "status": {"$in": ["scheduled", "confirmed"]},
        "startTime": {"$lt": end_time},
        "endTime": {"$gt": start_time},
    }
    if exclude_appointment_id:
        query["_id"] = {"$ne": exclude_appointment_id}

    if await db.appointments.find_one(query):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Time conflict for this dentist at {start_time}",
        )


def _slot_fields(dentist_id: ObjectId, appointment_date: datetime, start_time: str, end_time: str, active: bool) -> Dict[str, Any]:
    """Create UTC minute keys so a unique index can serialize overlapping bookings."""
    try:
        clinic_timezone = _clinic_timezone()
        start_clock = datetime.strptime(start_time, "%H:%M").time()
        end_clock = datetime.strptime(end_time, "%H:%M").time()
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid clinic timezone or appointment time") from None

    source_timezone = appointment_date.tzinfo or clinic_timezone
    slot_start = datetime.combine(appointment_date.date(), start_clock, tzinfo=source_timezone).astimezone(timezone.utc)
    slot_end = datetime.combine(appointment_date.date(), end_clock, tzinfo=source_timezone).astimezone(timezone.utc)
    if slot_end <= slot_start:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End time must be after start time")

    minute_keys = []
    cursor = slot_start
    while cursor < slot_end:
        minute_keys.append(cursor.strftime("%Y%m%d%H%M"))
        cursor += timedelta(minutes=1)
    return {
        "doctorId": dentist_id,
        "slotDateTime": slot_start,
        "slotMinuteKeys": minute_keys,
        "slotActive": active,
    }
