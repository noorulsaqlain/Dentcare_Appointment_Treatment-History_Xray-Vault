from datetime import datetime, timezone

import pytest
from bson import ObjectId
from fastapi import HTTPException

from app.core.config import settings
from app.services.appointment_conflicts import _clinic_timezone, _slot_fields, check_appointment_conflict


def test_active_appointment_slot_keys_cover_overlaps_and_respect_clinic_timezone():
    dentist_id = ObjectId()
    appointment_date = datetime.fromisoformat("2030-06-01")

    first = _slot_fields(dentist_id, appointment_date, "10:00", "10:30", True)
    overlapping = _slot_fields(dentist_id, appointment_date, "10:29", "10:45", True)
    adjacent = _slot_fields(dentist_id, appointment_date, "10:30", "11:00", True)

    assert first["slotDateTime"].tzinfo == timezone.utc
    assert first["slotDateTime"].hour == 5
    assert set(first["slotMinuteKeys"]).intersection(overlapping["slotMinuteKeys"]) == {"203006010529"}
    assert not set(first["slotMinuteKeys"]).intersection(adjacent["slotMinuteKeys"])
    assert first["doctorId"] == overlapping["doctorId"] == adjacent["doctorId"] == dentist_id


def test_slot_keys_reject_invalid_or_reversed_times():
    with pytest.raises(HTTPException) as invalid:
        _slot_fields(ObjectId(), datetime(2030, 6, 1), "bad", "11:00", True)
    assert invalid.value.status_code == 400

    with pytest.raises(HTTPException) as reversed_range:
        _slot_fields(ObjectId(), datetime(2030, 6, 1), "11:00", "10:00", True)
    assert reversed_range.value.status_code == 400


def test_timezone_setting_uses_utc(monkeypatch):
    monkeypatch.setattr(settings, "CLINIC_TIMEZONE", "UTC")
    assert _clinic_timezone() is timezone.utc


@pytest.mark.asyncio
async def test_overlap_query_rejects_conflicting_active_appointment(mock_db):
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    dentist_id = ObjectId("60d5ec49f1b2c82e88a22222")
    await mock_db.appointments.insert_one({
        "clinicId": clinic_id,
        "dentistId": dentist_id,
        "date": datetime(2030, 6, 1, 0, 0),
        "startTime": "10:00",
        "endTime": "10:30",
        "status": "confirmed",
    })

    with pytest.raises(HTTPException) as conflict:
        await check_appointment_conflict(mock_db, dentist_id, "2030-06-01", "10:29", "10:45", clinic_id=str(clinic_id))
    assert conflict.value.status_code == 400
    assert "Time conflict" in conflict.value.detail


@pytest.mark.asyncio
async def test_overlap_query_allows_adjacent_cancelled_and_excluded_appointments(mock_db):
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    dentist_id = ObjectId("60d5ec49f1b2c82e88a22222")
    cancelled_id = ObjectId()
    adjacent_id = ObjectId()
    await mock_db.appointments.insert_one({"_id": cancelled_id, "clinicId": clinic_id, "dentist": dentist_id, "date": datetime(2030, 6, 1), "startTime": "10:00", "endTime": "10:30", "status": "cancelled"})
    await mock_db.appointments.insert_one({"_id": adjacent_id, "clinicId": clinic_id, "dentist": dentist_id, "date": datetime(2030, 6, 1), "startTime": "10:30", "endTime": "11:00", "status": "scheduled"})
    await check_appointment_conflict(mock_db, dentist_id, datetime(2030, 6, 1), "10:00", "10:30", clinic_id=str(clinic_id))
    await check_appointment_conflict(mock_db, dentist_id, "2030-06-01", "10:00", "10:30", exclude_appointment_id=adjacent_id, clinic_id=str(clinic_id))


@pytest.mark.asyncio
async def test_overlap_query_rejects_invalid_date(mock_db):
    with pytest.raises(HTTPException) as invalid:
        await check_appointment_conflict(mock_db, ObjectId(), "not-a-date", "10:00", "10:30", clinic_id="dentcare-default")
    assert invalid.value.status_code == 400
