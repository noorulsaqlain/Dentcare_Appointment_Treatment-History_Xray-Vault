from datetime import datetime, timedelta

import pytest
from bson import ObjectId

from app.api.routes.dashboard import get_dashboard_stats
from app.api.routes.xrays import list_xrays
from app.schemas.patient import EmergencyContactSchema
from app.services.appointment_conflicts import _clinic_timezone
from app.services.patient_service import update_emergency_contact


@pytest.mark.asyncio
async def test_dashboard_periods_and_no_show_rate(mock_db):
    clinic = ObjectId("60d5ec49f1b2c82e88a67890")
    user = {"id": "60d5ec49f1b2c82e88a11111", "clinicId": str(clinic), "role": "administrator"}
    today = datetime.now(_clinic_timezone()).replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
    for state in ("completed", "completed", "no-show", "scheduled"):
        await mock_db.appointments.insert_one({"clinicId": clinic, "date": today, "status": state})
    await mock_db.appointments.insert_one({"clinicId": clinic, "date": today - timedelta(days=40), "status": "no-show"})
    stats = (await get_dashboard_stats(user, mock_db))["data"]
    assert stats["totalAppointmentsToday"] == 4
    assert stats["appointmentsThisWeek"] == 4
    assert stats["appointmentsThisMonth"] == 4
    assert stats["monthlyNoShowRate"] == 33.3


@pytest.mark.asyncio
async def test_xray_date_type_search_and_pagination(mock_db):
    clinic = ObjectId("60d5ec49f1b2c82e88a67890")
    patient = ObjectId()
    user = {"id": "60d5ec49f1b2c82e88a11111", "clinicId": str(clinic), "role": "administrator"}
    await mock_db.patients.insert_one({"_id": patient, "clinicId": clinic, "name": "Example Patient"})
    for day in ("2026-01-01", "2026-02-01", "2026-02-02"):
        await mock_db.xrays.insert_one({"clinicId": clinic, "patient": patient, "type": "bitewing", "takenDate": day})
    result = await list_xrays(patient=None, type="bitewing", startDate="2026-02-01", endDate="2026-02-28",
                             search="Example", page=1, limit=1, current_user=user, db=mock_db)
    assert result["pagination"]["total"] == 2
    assert result["pagination"]["totalPages"] == 2
    assert len(result["data"]) == 1


@pytest.mark.asyncio
async def test_emergency_contact_is_persisted(mock_db):
    clinic = ObjectId("60d5ec49f1b2c82e88a67890")
    patient = ObjectId()
    user = {"id": "60d5ec49f1b2c82e88a11111", "clinicId": str(clinic), "role": "administrator"}
    await mock_db.patients.insert_one({"_id": patient, "clinicId": clinic, "name": "Example"})
    contact = EmergencyContactSchema(name="Example Contact", relationship="Sibling", phone="123456789")
    result = await update_emergency_contact(mock_db, str(patient), contact, user)
    assert result["data"]["emergencyContact"] == contact.model_dump()
    saved = await mock_db.patients.find_one({"_id": patient})
    assert saved["emergencyContact"]["phone"] == "123456789"
