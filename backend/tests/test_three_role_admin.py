
from datetime import datetime, timedelta, timezone
import pytest
from bson import ObjectId
from tests.test_phase03_workflows import staff, next_weekday, CLINIC_ID, DENTIST_ID

DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")

@pytest.mark.asyncio
async def test_admin_schedule_break_leave_and_booking(async_client, mock_db):
    day = next_weekday(0).date().isoformat()
    hours = {d: {"open": "10:00", "close": "18:00"} for d in DAYS}
    hours["monday"]["breaks"] = [{"start": "13:00", "end": "14:00"}]
    await mock_db.clinics.insert_one({"_id": str(CLINIC_ID), "name": "Clinic", "weeklyHours": hours})
    settings = {"name": "Ayesha Dental Care", "address": "Lahore", "phone": "03338393999",
                "slotDurationMinutes": 30, "weeklyHours": hours, "holidays": []}
    response = await async_client.put("/api/admin/clinic-settings", headers=staff("administrator"), json=settings)
    assert response.status_code == 200, response.text
    assert response.json()["data"]["name"] == settings["name"]
    assert (await async_client.put("/api/admin/clinic-settings", headers=staff("dentist"), json=settings)).status_code == 403
    bad = {**settings, "weeklyHours": {**hours, "monday": {"open": "10:00", "close": "18:00",
           "breaks": [{"start": "13:00", "end": "14:00"}, {"start": "13:30", "end": "15:00"}]}}}
    assert (await async_client.put("/api/admin/clinic-settings", headers=staff("administrator"), json=bad)).status_code == 400
    patient = ObjectId()
    await mock_db.patients.insert_one({"_id": patient, "clinicId": CLINIC_ID, "name": "Walk-in"})
    booking = {"patientId": str(patient), "dentistId": str(DENTIST_ID), "date": day,
               "startTime": "13:00", "duration": 30, "type": "checkup"}
    blocked = await async_client.post("/api/appointments", headers=staff("administrator"), json=booking)
    assert blocked.status_code == 400 and "break" in blocked.json()["detail"]
    slots = await async_client.get("/api/appointments/availability", headers=staff("administrator"),
                                   params={"date": day, "dentistId": str(DENTIST_ID)})
    assert slots.status_code == 200
    assert "13:00" not in [s["startTime"] for s in slots.json()["data"][0]["slots"]]
    schedule = {"availability": hours, "leaveDates": [day]}
    saved = await async_client.put(f"/api/admin/doctor-schedules/{DENTIST_ID}", headers=staff("administrator"), json=schedule)
    assert saved.status_code == 200, saved.text
    assert (await async_client.get("/api/admin/doctor-schedules", headers=staff("dentist"))).status_code == 403
    booking["startTime"] = "11:00"
    blocked = await async_client.post("/api/appointments", headers=staff("administrator"), json=booking)
    assert blocked.status_code == 400 and "leave" in blocked.json()["detail"]
    schedule["leaveDates"] = []
    assert (await async_client.put(f"/api/admin/doctor-schedules/{DENTIST_ID}", headers=staff("administrator"), json=schedule)).status_code == 200
    booked = await async_client.post("/api/appointments", headers=staff("administrator"), json=booking)
    assert booked.status_code == 201, booked.text
    appt = booked.json()["data"]["_id"]
    impact = await async_client.get("/api/admin/closure-impact", headers=staff("administrator"), params={"date": day})
    assert impact.status_code == 200 and impact.json()["data"][0]["patientName"] == "Walk-in"
    duplicate = await async_client.post("/api/appointments", headers=staff("administrator"), json=booking)
    assert duplicate.status_code in (400, 409)
    confirmed = await async_client.put(f"/api/appointments/{appt}/status", headers=staff("administrator"), json={"status": "confirmed"})
    assert confirmed.status_code == 200
    cancelled = await async_client.put(f"/api/appointments/{appt}/status", headers=staff("administrator"), json={"status": "cancelled"})
    assert cancelled.status_code == 200
    assert not (await mock_db.patients.find_one({"_id": patient})).get("careTeam")
    assert await mock_db.appointments.count_documents({}) == 1

@pytest.mark.asyncio
async def test_walk_in_deactivation_preserves_legacy_fields(async_client, mock_db):
    created = await async_client.post("/api/patients", headers=staff("administrator"), json={
        "name": "Walk In", "phone": "03001234567", "dateOfBirth": "1990-01-01", "gender": "other"})
    assert created.status_code == 201, created.text
    patient = created.json()["data"]["_id"]
    await mock_db.patients.update_one({"_id": ObjectId(patient)}, {"$set": {"billing": {"legacy": True}}})
    response = await async_client.delete(f"/api/patients/{patient}", headers=staff("administrator"))
    assert response.status_code == 200
    row = await mock_db.patients.find_one({"_id": ObjectId(patient)})
    assert row["status"] == "inactive" and row["billing"]["legacy"]
    booking = await async_client.post("/api/appointments", headers=staff("administrator"), json={
        "patientId": patient, "dentistId": str(DENTIST_ID), "date": next_weekday(0).date().isoformat(),
        "startTime": "11:00"})
    assert booking.status_code == 403

@pytest.mark.asyncio
async def test_clinic_scope_and_care_team_access(async_client, mock_db):
    patient = ObjectId()
    await mock_db.patients.insert_one({"_id": patient, "clinicId": CLINIC_ID, "name": "Private"})
    before = await async_client.get(f"/api/patients/{patient}", headers=staff("dentist"))
    assert before.status_code == 404
    booking = await async_client.post("/api/appointments", headers=staff("administrator"), json={
        "patientId": str(patient), "dentistId": str(DENTIST_ID), "date": next_weekday(0).date().isoformat(),
        "startTime": "11:00"})
    assert booking.status_code == 201, booking.text
    assert (await async_client.get(f"/api/patients/{patient}", headers=staff("dentist"))).status_code == 200
    other = ObjectId()
    await mock_db.patients.insert_one({"_id": other, "clinicId": ObjectId(), "name": "Other clinic",
                                       "careTeam": [DENTIST_ID]})
    assert (await async_client.get(f"/api/patients/{other}", headers=staff("dentist"))).status_code == 404


@pytest.mark.asyncio
async def test_patient_booking_doctor_records_and_patient_history(async_client, mock_db, monkeypatch):
    from tests.test_phase03_workflows import patient_headers
    from app.core.config import settings
    monkeypatch.setattr(settings, "XRAY_STORAGE_BACKEND", "mongodb")
    patient = ObjectId()
    await mock_db.patients.insert_one({"_id": patient, "clinicId": CLINIC_ID, "clerkUserId": "user_patient_123",
                                       "name": "Patient Test", "status": "active"})
    day = next_weekday(0).date().isoformat()
    booking = await async_client.post("/api/appointments", headers=patient_headers(), json={
        "patientId": str(patient), "dentistId": str(DENTIST_ID), "date": day, "startTime": "11:00"})
    assert booking.status_code == 201, booking.text
    appointment = booking.json()["data"]["_id"]
    moved = await async_client.put(f"/api/appointments/{appointment}/reschedule", headers=patient_headers(),
        json={"dentistId": str(DENTIST_ID), "date": day, "startTime": "11:30", "duration": 30})
    assert moved.status_code == 200, moved.text
    confirmed = await async_client.put(f"/api/appointments/{appointment}/status", headers=staff("dentist"),
                                       json={"status": "confirmed"})
    assert confirmed.status_code == 200, confirmed.text
    treatment = await async_client.post("/api/treatments", headers=staff("dentist"), json={
        "patientId": str(patient), "appointmentId": appointment, "treatmentType": "Checkup", "diagnosis": "Clinical assessment"})
    assert treatment.status_code == 201, treatment.text
    image = bytes.fromhex("ffd8ffe000104a46494600010100000100010000")
    upload = await async_client.post("/api/xrays/upload", headers=staff("dentist"), data={"patientId": str(patient)},
                                     files={"file": ("scan.jpg", image, "image/jpeg")})
    assert upload.status_code == 201, upload.text
    xray = upload.json()["data"]["_id"]
    stream = await async_client.get(f"/api/xrays/{xray}/file", headers=patient_headers())
    assert stream.status_code == 200 and stream.content == image
    history = await async_client.get(f"/api/patients/{patient}/history", headers=patient_headers())
    assert history.status_code == 200 and history.json()["data"]["treatments"]
    cancelled = await async_client.put(f"/api/appointments/{appointment}/cancel", headers=patient_headers())
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["data"]["status"] == "cancelled"

