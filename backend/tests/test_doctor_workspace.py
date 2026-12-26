from datetime import datetime, timezone

import pytest
from bson import ObjectId

from tests.conftest import create_staff_test_headers

CLINIC = ObjectId("60d5ec49f1b2c82e88a67890")
DOCTOR = ObjectId("60d5ec49f1b2c82e88a22222")
OTHER_DOCTOR = ObjectId("60d5ec49f1b2c82e88a33333")


@pytest.mark.asyncio
async def test_scheduled_unassigned_patient_can_receive_care(async_client, mock_db):
    patient = ObjectId()
    await mock_db.patients.insert_one({
        "_id": patient, "clinicId": CLINIC, "assignedDentist": None,
        "name": "Scheduled Patient", "allergies": ["penicillin"], "status": "active",
    })
    await mock_db.appointments.insert_one({
        "clinicId": CLINIC, "patient": patient, "dentist": DOCTOR,
        "status": "confirmed", "date": datetime.now(timezone.utc),
    })
    await mock_db.xrays.insert_one({
        "clinicId": CLINIC, "patient": patient, "type": "bitewing",
    })
    headers = create_staff_test_headers(str(DOCTOR), "dentist")
    listing = await async_client.get("/api/patients", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["data"][0]["canAccessClinical"] is True
    detail = await async_client.get(f"/api/patients/{patient}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["data"]["allergies"] == ["penicillin"]
    xrays = await async_client.get("/api/xrays", headers=headers)
    assert xrays.status_code == 200
    assert xrays.json()["count"] == 1
    update = await async_client.put(f"/api/patients/{patient}", json={"status": "inactive"}, headers=headers)
    assert update.status_code == 200
    assert update.json()["data"]["status"] == "inactive"

    appointment = await mock_db.appointments.find_one({"patient": patient})
    status = await async_client.put(
        f"/api/appointments/{appointment['_id']}/status", json={"status": "completed"}, headers=headers
    )
    assert status.status_code == 200
    assert status.json()["data"]["status"] == "completed"

    created = await async_client.post("/api/treatments", headers=headers, json={
        "patientId": str(patient), "treatmentType": "Checkup", "diagnosis": "Routine review",
        "procedure": {"description": "Checkup"}, "status": "planned",
    })
    assert created.status_code == 201
    treatment_id = created.json()["data"]["_id"]
    edited = await async_client.put(f"/api/treatments/{treatment_id}", headers=headers, json={
        "procedure": {"description": "Review", "notes": "Clinical notes"},
        "cost": {"treatmentCost": 100, "discount": 10, "insuranceCovered": 20},
        "status": "in-progress",
    })
    assert edited.status_code == 200
    record = edited.json()["data"]
    assert record["procedure"] == "Review"
    assert record["cost"] == 70
    assert record["costDetails"]["finalAmount"] == 70
    assert record["status"] == "in-progress"


@pytest.mark.asyncio
async def test_doctor_can_create_patient(async_client):
    headers = create_staff_test_headers(str(DOCTOR), "dentist")
    result = await async_client.post("/api/patients", headers=headers, json={
        "name": "New Patient", "phone": "5550100", "dateOfBirth": "1990-01-01",
        "gender": "other",
    })
    assert result.status_code == 201
    assert result.json()["data"]["assignedDentist"] == str(DOCTOR)


@pytest.mark.asyncio
async def test_directory_does_not_expose_unassigned_or_other_clinic_charts(async_client, mock_db):
    unrelated, other_assigned, foreign = ObjectId(), ObjectId(), ObjectId()
    for patient, clinic, doctor in [
        (unrelated, CLINIC, None), (other_assigned, CLINIC, OTHER_DOCTOR),
        (foreign, ObjectId(), DOCTOR),
    ]:
        await mock_db.patients.insert_one({
            "_id": patient, "clinicId": clinic, "assignedDentist": doctor,
            "name": "Directory Patient", "medicalHistory": "Private", "allergies": ["Private"],
        })
    await mock_db.appointments.insert_one({
        "clinicId": CLINIC, "patient": unrelated, "dentist": DOCTOR, "status": "cancelled",
    })
    await mock_db.appointments.insert_one({
        "clinicId": CLINIC, "patient": other_assigned, "dentist": DOCTOR, "status": "confirmed",
    })
    headers = create_staff_test_headers(str(DOCTOR), "dentist")
    result = await async_client.get("/api/patients", headers=headers)
    rows = result.json()["data"]
    assert {row["_id"] for row in rows} == {str(unrelated), str(other_assigned)}
    assert all(not row["canAccessClinical"] for row in rows)
    assert all("medicalHistory" not in row and "allergies" not in row for row in rows)
    for patient in (unrelated, other_assigned, foreign):
        response = await async_client.get(f"/api/patients/{patient}/history", headers=headers)
        assert response.status_code == 404
    assert (await async_client.get(f"/api/patients/{other_assigned}", headers=headers)).status_code == 404
