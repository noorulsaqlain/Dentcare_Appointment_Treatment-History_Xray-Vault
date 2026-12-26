from datetime import datetime, timedelta, timezone

import pytest
from bson import ObjectId

from tests.conftest import create_staff_test_headers, create_test_clerk_token
import app.api.routes.admin_management as admin_management_route


CLINIC_ID = ObjectId("60d5ec49f1b2c82e88a67890")
PATIENT_ID = ObjectId("60d5ec49f1b2c82e88a44444")
DENTIST_ID = ObjectId("60d5ec49f1b2c82e88a22222")


def staff(role):
    ids = {"administrator": "60d5ec49f1b2c82e88a11111", "dentist": str(DENTIST_ID), "receptionist": "60d5ec49f1b2c82e88a33333"}
    return create_staff_test_headers(ids[role], role)


def patient_headers():
    token = create_test_clerk_token(sub="user_patient_123", email="patient@dentcare.com", role="patient")
    return {"Authorization": f"Bearer {token}"}


def next_weekday(target_weekday: int, hour: int = 11):
    today = datetime.now(timezone.utc).date()
    days = (target_weekday - today.weekday()) % 7 or 7
    return datetime.combine(today + timedelta(days=days), datetime.min.time()).replace(hour=hour)


@pytest.mark.asyncio
async def test_clinic_service_is_admin_managed_and_available_to_clinic(async_client):
    forbidden = await async_client.post("/api/admin/services", json={"name": "Cleaning", "price": 20}, headers=staff("receptionist"))
    assert forbidden.status_code == 403

    created = await async_client.post("/api/admin/services", json={"name": "Cleaning", "description": "Scale and polish", "durationMinutes": 45, "price": 2500}, headers=staff("administrator"))
    assert created.status_code == 201, created.text
    listing = await async_client.get("/api/services", headers=staff("receptionist"))
    assert listing.status_code == 200
    assert listing.json()["data"][0]["durationMinutes"] == 45


@pytest.mark.asyncio
async def test_admin_clinic_hours_intersect_with_dentist_availability(async_client, mock_db):
    clinic_id = str(CLINIC_ID)
    clinic_hours = {day: ({"open": "10:00", "close": "18:00"} if day != "sunday" else {"closed": True}) for day in
                    ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")}
    clinic_hours["monday"] = {"open": "12:00", "close": "16:00"}
    await mock_db.clinics.insert_one({"_id": clinic_id, "weeklyHours": clinic_hours, "holidays": []})
    saved = await async_client.put("/api/admin/clinic-settings", headers=staff("administrator"), json={"weeklyHours": clinic_hours, "holidays": []})
    assert saved.status_code == 200, saved.text

    dentist_hours = {day: ({"open": "10:00", "close": "18:00"} if day != "sunday" else {"closed": True}) for day in
                     ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")}
    dentist_hours["monday"] = {"open": "13:00", "close": "15:00"}
    changed = await async_client.put("/api/appointments/my-availability", headers=staff("dentist"), json={"availability": dentist_hours})
    assert changed.status_code == 200, changed.text

    monday = next_weekday(0).date().isoformat()
    available = await async_client.get(f"/api/appointments/availability?date={monday}&dentistId={DENTIST_ID}", headers=staff("receptionist"))
    assert available.status_code == 200, available.text
    assert [slot["startTime"] for slot in available.json()["data"][0]["slots"]] == ["13:00", "13:30", "14:00", "14:30"]


@pytest.mark.asyncio
async def test_availability_respects_default_weekend_closure(async_client):
    next_sunday = (datetime.now(timezone.utc).date() + timedelta(days=(6 - datetime.now(timezone.utc).weekday()) % 7 or 7)).isoformat()
    response = await async_client.get(f"/api/appointments/availability?date={next_sunday}", headers=staff("receptionist"))
    assert response.status_code == 200, response.text
    assert response.json()["data"] == []


@pytest.mark.asyncio
async def test_past_dates_and_clinic_holidays_cannot_be_booked(async_client, mock_db):
    await mock_db.patients.insert_one({"_id": PATIENT_ID, "clinicId": CLINIC_ID, "name": "Booking patient"})
    past_date = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
    past = await async_client.post("/api/appointments", headers=staff("receptionist"), json={
        "patientId": str(PATIENT_ID), "dentistId": str(DENTIST_ID), "date": past_date,
        "startTime": "11:00", "endTime": "11:30", "duration": 30, "type": "checkup",
    })
    assert past.status_code == 400
    assert "past" in past.json()["detail"].lower()

    holiday = next_weekday(0).date().isoformat()
    await mock_db.clinics.insert_one({"_id": str(CLINIC_ID), "weeklyHours": {
        "monday": {"open": "10:00", "close": "18:00"}, "tuesday": {"open": "10:00", "close": "18:00"},
        "wednesday": {"open": "10:00", "close": "18:00"}, "thursday": {"open": "10:00", "close": "18:00"},
        "friday": {"open": "10:00", "close": "18:00"}, "saturday": {"open": "10:00", "close": "18:00"},
        "sunday": {"closed": True},
    }, "holidays": [{"date": holiday, "name": "Clinic holiday"}]})
    closed = await async_client.post("/api/appointments", headers=staff("receptionist"), json={
        "patientId": str(PATIENT_ID), "dentistId": str(DENTIST_ID), "date": holiday,
        "startTime": "11:00", "endTime": "11:30", "duration": 30, "type": "checkup",
    })
    assert closed.status_code == 400
    assert "holiday" in closed.json()["detail"].lower()


@pytest.mark.asyncio
async def test_appointment_booking_rejects_outside_clinic_hours(async_client, mock_db):
    await mock_db.patients.insert_one({"_id": PATIENT_ID, "clinicId": CLINIC_ID, "name": "Booking patient"})
    appointment_date = next_weekday(0).date().isoformat()
    response = await async_client.post("/api/appointments", headers=staff("receptionist"), json={
        "patientId": str(PATIENT_ID), "dentistId": str(DENTIST_ID), "date": appointment_date,
        "startTime": "08:00", "endTime": "08:30", "duration": 30, "type": "checkup",
    })
    assert response.status_code == 400
    assert "clinic hours" in response.json()["detail"].lower()
    assert await mock_db.appointments.count_documents({}) == 0


@pytest.mark.asyncio
async def test_patient_cannot_reschedule_another_patients_appointment(async_client, mock_db):
    linked_patient_id = ObjectId()
    other_patient_id = ObjectId()
    await mock_db.patients.insert_one({"_id": linked_patient_id, "clinicId": CLINIC_ID, "clerkUserId": "user_patient_123", "name": "Own record"})
    await mock_db.patients.insert_one({"_id": other_patient_id, "clinicId": CLINIC_ID, "name": "Another record"})
    appointment_id = ObjectId()
    await mock_db.appointments.insert_one({"_id": appointment_id, "clinicId": CLINIC_ID, "patientId": other_patient_id, "dentistId": DENTIST_ID,
                                            "date": next_weekday(0), "startTime": "11:00", "endTime": "11:30", "duration": 30, "status": "confirmed"})
    response = await async_client.put(f"/api/appointments/{appointment_id}/reschedule", headers=patient_headers(), json={
        "date": next_weekday(1).date().isoformat(), "startTime": "12:00", "duration": 30,
    })
    assert response.status_code == 404
    saved = await mock_db.appointments.find_one({"_id": appointment_id})
    assert saved["startTime"] == "11:00"


@pytest.mark.asyncio
async def test_patient_can_read_and_update_own_medical_information(async_client, mock_db):
    await mock_db.patients.insert_one({"_id": ObjectId(), "clinicId": CLINIC_ID, "clerkUserId": "user_patient_123", "name": "Patient", "allergies": []})
    headers = patient_headers()
    response = await async_client.put("/api/patients/me/medical-history", headers=headers, json={
        "allergies": ["latex"], "medications": ["medicine A"], "chronicConditions": ["asthma"], "bloodGroup": "A+", "notes": "Carry inhaler",
    })
    assert response.status_code == 200, response.text
    record = (await async_client.get("/api/patients/me", headers=headers)).json()["data"]
    assert record["allergies"] == ["latex"]
    assert record["medications"] == ["medicine A"]
    assert record["chronicConditions"] == ["asthma"]
    assert record["medicalHistory"] == "Carry inhaler"


@pytest.mark.asyncio
async def test_notification_list_and_mark_read_are_user_scoped(async_client, mock_db):
    own = await mock_db.notifications.insert_one({"userId": str(PATIENT_ID), "clinicId": str(CLINIC_ID), "title": "Own notice", "message": "Only for this account", "read": False})
    foreign = await mock_db.notifications.insert_one({"userId": "different-user", "clinicId": str(CLINIC_ID), "title": "Private notice", "message": "Not yours", "read": False})
    headers = patient_headers()
    listing = await async_client.get("/api/notifications", headers=headers)
    assert listing.status_code == 200
    assert [item["title"] for item in listing.json()["data"]] == ["Own notice"]
    denied = await async_client.put(f"/api/notifications/{foreign.inserted_id}/read", headers=headers)
    assert denied.status_code == 404
    marked = await async_client.put(f"/api/notifications/{own.inserted_id}/read", headers=headers)
    assert marked.status_code == 200
    assert (await mock_db.notifications.find_one({"_id": own.inserted_id}))["read"] is True


@pytest.mark.asyncio
async def test_receptionist_checkin_and_admin_csv_export(async_client, mock_db):
    patient_id = ObjectId()
    await mock_db.patients.insert_one({"_id": patient_id, "clinicId": CLINIC_ID, "name": "=Formula Patient", "phone": "555-1000"})
    appointment_id = ObjectId()
    await mock_db.appointments.insert_one({"_id": appointment_id, "clinicId": CLINIC_ID, "patientId": patient_id, "dentistId": DENTIST_ID,
                                            "date": next_weekday(0), "startTime": "11:00", "endTime": "11:30", "status": "confirmed"})
    checked = await async_client.put(f"/api/appointments/{appointment_id}/check-in", headers=staff("receptionist"), json={"status": "checked-in"})
    assert checked.status_code == 200
    assert checked.json()["data"]["checkInStatus"] == "checked-in"

    export = await async_client.get("/api/admin/exports/patients.csv", headers=staff("administrator"))
    assert export.status_code == 200
    assert "text/csv" in export.headers["content-type"]
    assert "'=Formula Patient" in export.text


@pytest.mark.asyncio
async def test_staff_password_reset_keeps_secret_hidden_and_expires_old_session(async_client, mock_db, monkeypatch):
    old_dentist_session = staff("dentist")
    monkeypatch.setattr(admin_management_route, "staff_accounts_from_settings", lambda: [{"role": "dentist", "password": "hidden-config-secret"}])
    monkeypatch.setattr(admin_management_route, "hash_staff_password", lambda password: b"new-hash")
    response = await async_client.post(f"/api/admin/users/{DENTIST_ID}/reset-password", headers=staff("administrator"))
    assert response.status_code == 200
    assert "hidden-config-secret" not in response.text
    saved = await mock_db.users_staff.find_one({"_id": DENTIST_ID})
    assert saved["passwordHash"] == "new-hash"
    assert saved.get("passwordUpdatedAt")

    denied = await async_client.get("/api/appointments/dentists", headers=old_dentist_session)
    assert denied.status_code == 401
