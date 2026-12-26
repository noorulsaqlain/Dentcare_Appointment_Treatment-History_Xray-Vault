import asyncio
from datetime import datetime, timezone

import pytest
from bson import ObjectId

from app.database.connection import get_database, get_database_if_available
from app.main import app
from tests.conftest import create_staff_test_headers, create_test_clerk_token
from app.core.config import settings


ROLE_SUBJECTS = {
    "administrator": "user_admin_123",
    "dentist": "user_dentist_123",
    "receptionist": "user_reception_123",
    "patient": "user_patient_123",
}
ROLE_USER_IDS = {
    "administrator": "60d5ec49f1b2c82e88a11111",
    "dentist": "60d5ec49f1b2c82e88a22222",
    "receptionist": "60d5ec49f1b2c82e88a33333",
}


def auth(role):
    if role == "patient":
        token = create_test_clerk_token(sub=ROLE_SUBJECTS[role])
        return {"Authorization": f"Bearer {token}"}
    return create_staff_test_headers(ROLE_USER_IDS[role], role)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("path", "allowed_roles"),
    [
        ("/api/admin/users", {"administrator"}),
        ("/api/admin/audit-log", {"administrator"}),
        ("/api/xrays", {"administrator", "dentist", "patient"}),
        ("/api/treatments", {"administrator", "dentist"}),
        ("/api/dashboard/stats", {"administrator", "dentist", "receptionist"}),
        ("/api/dashboard/treatment-trends", {"administrator", "dentist", "receptionist"}),
        ("/api/dashboard/appointments-by-status", {"administrator", "dentist", "receptionist"}),
        ("/api/dashboard/revenue-trends", {"administrator", "receptionist"}),
        ("/api/admin/user-stats", {"administrator"}),
    ],
)
async def test_core_endpoint_role_matrix(async_client, path, allowed_roles):
    """Staff-only endpoints reject every signed-in account with the wrong role."""
    for role in ROLE_SUBJECTS:
        response = await async_client.get(path, headers=auth(role))
        assert response.status_code == (200 if role in allowed_roles else 403), (path, role, response.text)


@pytest.mark.asyncio
async def test_wrong_role_request_is_audited(async_client, mock_db):
    response = await async_client.get("/api/admin/users", headers=auth("patient"))
    assert response.status_code == 403
    event = await mock_db.audit_logs.find_one({"action": "DENIED_ACCESS"})
    assert event is not None
    assert event["details"]["reason"] == "role_not_allowed"


@pytest.mark.asyncio
async def test_receptionist_patient_response_hides_clinical_details(async_client, mock_db):
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    patient_id = ObjectId()
    await mock_db.patients.insert_one({
        "_id": patient_id,
        "clinicId": clinic_id,
        "name": "Private Chart",
        "phone": "555-0100",
        "medicalHistory": "Clinical note",
        "allergies": ["penicillin"],
        "bloodGroup": "A+",
    })
    await mock_db.treatments.insert_one({
        "_id": ObjectId(),
        "clinicId": clinic_id,
        "patient": patient_id,
        "diagnosis": "Private diagnosis",
    })

    response = await async_client.get(f"/api/patients/{patient_id}", headers=auth("receptionist"))
    assert response.status_code == 200
    record = response.json()["data"]
    assert not {"medicalHistory", "allergies", "bloodGroup"}.intersection(record)

    history = await async_client.get(f"/api/patients/{patient_id}/history", headers=auth("receptionist"))
    assert history.status_code == 200
    assert history.json()["data"]["treatments"] == []
    assert history.json()["data"]["xrays"] == []


@pytest.mark.asyncio
async def test_dentist_cannot_open_unassigned_patient_chart(async_client, mock_db):
    patient_id = ObjectId()
    await mock_db.patients.insert_one({
        "_id": patient_id,
        "clinicId": ObjectId("60d5ec49f1b2c82e88a67890"),
        "assignedDentist": ObjectId("60d5ec49f1b2c82e88a33333"),
        "name": "Other Doctor Patient",
    })
    response = await async_client.get(f"/api/patients/{patient_id}", headers=auth("dentist"))
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_dentist_appointment_redacts_unassigned_patient_clinical_details(async_client, mock_db):
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    patient_id = ObjectId()
    await mock_db.patients.insert_one({
        "_id": patient_id,
        "clinicId": clinic_id,
        "assignedDentist": ObjectId("60d5ec49f1b2c82e88a33333"),
        "firstName": "Private",
        "lastName": "Patient",
        "allergies": ["penicillin"],
        "medicalHistory": "Private medical history",
        "bloodGroup": "A+",
    })
    await mock_db.appointments.insert_one({
        "_id": ObjectId(),
        "clinicId": clinic_id,
        "patient": patient_id,
        "dentist": ObjectId("60d5ec49f1b2c82e88a22222"),
        "status": "scheduled",
        "date": datetime.now(timezone.utc),
    })

    response = await async_client.get("/api/appointments", headers=auth("dentist"))
    assert response.status_code == 200
    patient = response.json()["data"][0]["patient"]
    assert patient["fullName"] == "Private Patient"
    assert not {"allergies", "medicalHistory", "bloodGroup"}.intersection(patient)


@pytest.mark.asyncio
async def test_dentist_dashboard_analytics_are_limited_to_assigned_patients(async_client, mock_db):
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    assigned_patient_id = ObjectId()
    other_patient_id = ObjectId()
    await mock_db.patients.insert_one({
        "_id": assigned_patient_id,
        "clinicId": clinic_id,
        "assignedDentist": ObjectId("60d5ec49f1b2c82e88a22222"),
        "name": "Assigned Patient",
    })
    await mock_db.patients.insert_one({
        "_id": other_patient_id,
        "clinicId": clinic_id,
        "assignedDentist": ObjectId("60d5ec49f1b2c82e88a33333"),
        "name": "Other Patient",
    })
    for patient_id in (assigned_patient_id, other_patient_id):
        await mock_db.treatments.insert_one({"clinicId": clinic_id, "patient": patient_id, "status": "planned"})
        await mock_db.xrays.insert_one({"clinicId": clinic_id, "patient": patient_id})
    today = datetime.now()
    await mock_db.appointments.insert_one({
        "clinicId": clinic_id,
        "dentist": ObjectId("60d5ec49f1b2c82e88a22222"),
        "patient": assigned_patient_id,
        "date": today,
        "status": "scheduled",
    })
    await mock_db.appointments.insert_one({
        "clinicId": clinic_id,
        "dentist": ObjectId("60d5ec49f1b2c82e88a33333"),
        "patient": other_patient_id,
        "date": today,
        "status": "scheduled",
    })

    response = await async_client.get("/api/dashboard/stats", headers=auth("dentist"))
    assert response.status_code == 200
    stats = response.json()["data"]
    assert stats["totalPatients"] == 1
    assert stats["totalTreatments"] == 1
    assert stats["totalXRays"] == 1
    assert stats["totalAppointmentsToday"] == 1
    assert stats["monthlyRevenue"] == 0


@pytest.mark.asyncio
async def test_dentist_cannot_view_clinic_revenue_trends(async_client):
    response = await async_client.get("/api/dashboard/revenue-trends", headers=auth("dentist"))
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_receptionist_cannot_open_patient_treatment_endpoint(async_client):
    response = await async_client.get(f"/api/treatments/patient/{ObjectId()}", headers=auth("receptionist"))
    assert response.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "path",
    ["/api/admin/users", "/api/admin/audit-log", "/api/xrays", "/api/treatments", "/api/dashboard/stats"],
)
async def test_protected_route_without_token_is_401(async_client, path):
    response = await async_client.get(path)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_missing_token_stays_401_when_database_is_unavailable(async_client):
    app.dependency_overrides[get_database] = lambda: None
    app.dependency_overrides[get_database_if_available] = lambda: None
    response = await async_client.get("/api/admin/users")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_valid_token_gets_clear_503_when_database_is_unavailable(async_client):
    app.dependency_overrides[get_database] = lambda: None
    app.dependency_overrides[get_database_if_available] = lambda: None
    response = await async_client.get("/api/auth/me", headers=auth("administrator"))
    assert response.status_code == 503
    assert "unavailable" in response.json()["error"].lower()


@pytest.mark.asyncio
async def test_clinic_a_cannot_read_or_change_clinic_b_records(async_client, mock_db):
    clinic_b = "60d5ec49f1b2c82e88a67891"
    patient_id = ObjectId()
    appointment_id = ObjectId()
    treatment_id = ObjectId()
    xray_id = ObjectId()
    invoice_id = ObjectId()
    user_id = ObjectId()
    now = datetime.now(timezone.utc)

    await mock_db.users.insert_one({
        "_id": user_id, "clerkId": "clinic_b_dentist", "name": "Clinic B Dentist",
        "email": "clinic-b@example.com", "role": "dentist", "clinicId": clinic_b,
        "isActive": True, "status": "active",
    })
    await mock_db.patients.insert_one({
        "_id": patient_id, "name": "Clinic B Patient", "email": "clinic-b-patient@example.com",
        "patientNumber": "PT-QA-0001", "clinicId": clinic_b, "createdAt": now,
    })
    await mock_db.appointments.insert_one({
        "_id": appointment_id, "patientId": patient_id, "dentistId": user_id,
        "date": now, "startTime": "09:00", "endTime": "09:30", "status": "scheduled",
        "clinicId": clinic_b, "createdAt": now,
    })
    await mock_db.treatments.insert_one({
        "_id": treatment_id, "patientId": patient_id, "dentistId": user_id,
        "status": "planned", "clinicId": clinic_b, "createdAt": now,
    })
    await mock_db.xrays.insert_one({
        "_id": xray_id, "patientId": patient_id, "clinicId": clinic_b, "filePath": "missing-qa-file",
        "createdAt": now,
    })
    await mock_db.invoices.insert_one({
        "_id": invoice_id, "patientId": patient_id, "clinicId": clinic_b,
        "invoiceNumber": "INV-QA-0001", "total": 10, "balance": 10, "createdAt": now,
    })
    await mock_db.audit_logs.insert_one({
        "clinicId": clinic_b, "action": "QA_ONLY", "timestamp": now,
    })

    headers = auth("administrator")
    expected_not_found = [
        f"/api/patients/{patient_id}",
        f"/api/patients/{patient_id}/history",
        f"/api/appointments/{appointment_id}",
        f"/api/treatments/{treatment_id}",
        f"/api/xrays/{xray_id}",
        f"/api/xrays/{xray_id}/file",
        f"/api/invoices/{invoice_id}",
    ]
    for path in expected_not_found:
        response = await async_client.get(path, headers=headers)
        assert response.status_code == 404, (path, response.status_code, response.text)

    for path in ("/api/patients", "/api/appointments", "/api/treatments", "/api/xrays", "/api/invoices", "/api/admin/audit-log"):
        response = await async_client.get(path, headers=headers)
        assert "Clinic B Patient" not in response.text
        assert "INV-QA-0001" not in response.text
        assert "QA_ONLY" not in response.text

    denied_change = await async_client.put(
        f"/api/admin/users/{user_id}/role", json={"role": "receptionist"}, headers=headers
    )
    assert denied_change.status_code == 410


@pytest.mark.asyncio
async def test_patient_can_only_read_linked_records(async_client, mock_db):
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    own_patient_id = ObjectId()
    other_patient_id = ObjectId()
    other_appointment_id = ObjectId()
    other_treatment_id = ObjectId()
    other_xray_id = ObjectId()
    now = datetime.now(timezone.utc)
    await mock_db.patients.insert_one({
        "_id": own_patient_id, "email": "patient@dentcare.com", "clinicId": clinic_id,
        "name": "Signed In Patient", "createdAt": now,
    })
    await mock_db.patients.insert_one({
        "_id": other_patient_id, "email": "other@dentcare.com", "clinicId": clinic_id,
        "name": "Other Patient", "createdAt": now,
    })
    await mock_db.appointments.insert_one({
        "_id": other_appointment_id, "patientId": other_patient_id, "clinicId": clinic_id,
        "status": "scheduled", "date": now, "createdAt": now,
    })
    await mock_db.treatments.insert_one({
        "_id": other_treatment_id, "patientId": other_patient_id, "clinicId": clinic_id,
        "status": "planned", "createdAt": now,
    })
    await mock_db.xrays.insert_one({
        "_id": other_xray_id, "patientId": other_patient_id, "clinicId": clinic_id,
        "filePath": "missing-qa-file", "createdAt": now,
    })

    headers = auth("patient")
    for path in (
        f"/api/patients/{other_patient_id}",
        f"/api/patients/{other_patient_id}/history",
        f"/api/appointments/{other_appointment_id}",
        f"/api/treatments/patient/{other_patient_id}",
        f"/api/xrays/patient/{other_patient_id}",
    ):
        response = await async_client.get(path, headers=headers)
        assert response.status_code == 404, (path, response.status_code, response.text)

    invoices = await async_client.get("/api/invoices", headers=headers)
    assert invoices.status_code == 200
    assert "Other Patient" not in invoices.text


@pytest.mark.asyncio
async def test_receptionist_can_edit_contact_but_not_clinical_data(async_client, mock_db):
    patient_id = ObjectId()
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    await mock_db.patients.insert_one({
        "_id": patient_id, "name": "Existing Patient", "email": "existing@example.com",
        "phone": "555-1000", "clinicId": clinic_id,
    })
    headers = auth("receptionist")

    contact_update = await async_client.put(
        f"/api/patients/{patient_id}", json={"phone": "555-2000"}, headers=headers
    )
    assert contact_update.status_code == 200
    assert (await mock_db.patients.find_one({"_id": patient_id}))['phone'] == "555-2000"

    clinical_update = await async_client.put(
        f"/api/patients/{patient_id}", json={"medicalHistory": {"notes": "forbidden"}}, headers=headers
    )
    assert clinical_update.status_code == 403

    clinical_history_update = await async_client.put(
        f"/api/patients/{patient_id}/medical-history",
        json={"allergies": ["latex"]},
        headers=headers,
    )
    assert clinical_history_update.status_code == 403


@pytest.mark.asyncio
async def test_patient_delete_is_blocked_when_related_records_exist(async_client, mock_db):
    patient_id = ObjectId()
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    await mock_db.patients.insert_one({"_id": patient_id, "clinicId": clinic_id, "name": "Retained Patient"})
    await mock_db.treatments.insert_one({"patientId": patient_id, "clinicId": clinic_id})

    response = await async_client.delete(f"/api/patients/{patient_id}", headers=auth("administrator"))
    assert response.status_code == 409
    assert await mock_db.patients.find_one({"_id": patient_id}) is not None


@pytest.mark.asyncio
async def test_xray_upload_rejects_executable_and_mismatched_file_types(async_client, mock_db):
    patient_id = ObjectId()
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    await mock_db.patients.insert_one({
        "_id": patient_id,
        "clinicId": clinic_id,
        "assignedDentist": ObjectId("60d5ec49f1b2c82e88a22222"),
        "name": "X-Ray Patient",
    })
    headers = auth("dentist")

    executable = await async_client.post(
        "/api/xrays/upload",
        headers=headers,
        data={"patientId": str(patient_id)},
        files={"file": ("payload.exe", b"not-an-image", "image/png")},
    )
    assert executable.status_code == 400

    jpeg_bytes = bytes.fromhex("ffd8ffe000104a46494600010100000100010000")
    mismatch = await async_client.post(
        "/api/xrays/upload",
        headers=headers,
        data={"patientId": str(patient_id)},
        files={"file": ("scan.png", jpeg_bytes, "image/png")},
    )
    assert mismatch.status_code == 400


@pytest.mark.asyncio
async def test_xray_upload_and_stream_use_mongodb_storage(async_client, mock_db, monkeypatch):
    monkeypatch.setattr(settings, "XRAY_STORAGE_BACKEND", "mongodb")
    patient_id = ObjectId()
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    await mock_db.patients.insert_one({
        "_id": patient_id,
        "clinicId": clinic_id,
        "assignedDentist": ObjectId("60d5ec49f1b2c82e88a22222"),
        "name": "Durable X-Ray Patient",
    })
    image_bytes = bytes.fromhex("ffd8ffe000104a46494600010100000100010000")
    uploaded = await async_client.post(
        "/api/xrays/upload",
        headers=auth("dentist"),
        data={"patientId": str(patient_id)},
        files={"file": ("patient scan.jpg", image_bytes, "image/jpeg")},
    )
    assert uploaded.status_code == 201, uploaded.text
    xray = uploaded.json()["data"]
    assert xray["fileStorage"] == "mongodb"
    assert "filePath" not in xray
    stored = await mock_db.xray_files.find_one({"xrayId": ObjectId(xray["_id"])})
    assert stored["data"] == image_bytes

    streamed = await async_client.get(f"/api/xrays/{xray['_id']}/file", headers=auth("dentist"))
    assert streamed.status_code == 200
    assert streamed.content == image_bytes
    assert streamed.headers["content-type"] == "image/jpeg"

    signed_url = await async_client.post(f"/api/xrays/{xray['_id']}/access-url", headers=auth("dentist"))
    assert signed_url.status_code == 200, signed_url.text
    signed_data = signed_url.json()
    assert signed_data["expiresIn"] == 300
    signed_stream = await async_client.get(signed_data["url"])
    assert signed_stream.status_code == 200
    assert signed_stream.content == image_bytes
    tampered_url = signed_data["url"].replace("token=", "token=x")
    assert (await async_client.get(tampered_url)).status_code == 403


@pytest.mark.asyncio
async def test_patient_xray_list_uses_clerk_user_mapping(async_client, mock_db):
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    own_patient_id = ObjectId()
    other_patient_id = ObjectId()
    await mock_db.patients.insert_one({"_id": own_patient_id, "clinicId": clinic_id, "clerkUserId": "user_patient_123", "name": "Own Patient"})
    await mock_db.patients.insert_one({"_id": other_patient_id, "clinicId": clinic_id, "clerkUserId": "another_clerk_user", "name": "Other Patient"})
    await mock_db.xrays.insert_one({"clinicId": clinic_id, "patientId": own_patient_id, "takenDate": "2026-12-01"})
    await mock_db.xrays.insert_one({"clinicId": clinic_id, "patientId": other_patient_id, "takenDate": "2026-12-02"})

    own = await async_client.get("/api/xrays", headers=auth("patient"))
    assert own.status_code == 200
    assert own.json()["count"] == 1
    assert own.json()["data"][0]["patientId"] == str(own_patient_id)

    foreign = await async_client.get(f"/api/xrays?patient={other_patient_id}", headers=auth("patient"))
    assert foreign.status_code == 404


@pytest.mark.asyncio
async def test_invoice_writes_are_not_available_to_dentists(async_client):
    response = await async_client.post(
        "/api/invoices",
        headers=auth("dentist"),
        json={"patientId": str(ObjectId()), "items": [], "subtotal": 0, "total": 0},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_patient_number_and_invoice_counters_are_atomic_per_clinic(mock_db):
    from app.services.invoice_service import generate_invoice_number
    from app.services.patient_service import generate_patient_id

    clinic_a = "clinic-a"
    clinic_b = "clinic-b"
    patients, invoices = await asyncio.gather(
        asyncio.gather(*(generate_patient_id(mock_db, clinic_a) for _ in range(20))),
        asyncio.gather(*(generate_invoice_number(mock_db, clinic_a) for _ in range(20))),
    )
    assert len(set(patients)) == 20
    assert len(set(invoices)) == 20
    assert await generate_patient_id(mock_db, clinic_b) == patients[0]
    assert await generate_invoice_number(mock_db, clinic_b) == invoices[0]


@pytest.mark.asyncio
async def test_workspace_records_role_hint_mismatch_in_audit(async_client, mock_db):
    headers = {**auth("dentist"), "X-DentCare-Selected-Role": "patient"}
    response = await async_client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["data"]["role"] == "dentist"
    event = await mock_db.audit_logs.find_one({"action": "ROLE_MISMATCH"})
    assert event is not None
    assert event["details"] == {"selectedRole": "patient", "assignedRole": "dentist"}
    assert event["performedBy"] is not None
    assert event["createdAt"] is not None


@pytest.mark.asyncio
async def test_ten_simultaneous_first_logins_create_one_user_and_patient(async_client, mock_db):
    sub = "user_concurrent_patient_10"
    token = create_test_clerk_token(sub=sub, email="concurrent-patient@example.com", name="Concurrent Patient")
    headers = {"Authorization": f"Bearer {token}"}
    responses = await asyncio.gather(*(async_client.get("/api/auth/me", headers=headers) for _ in range(10)))
    assert all(response.status_code == 200 for response in responses)
    user = await mock_db.users.find_one({"clerkId": sub})
    assert user is not None
    assert await mock_db.users.count_documents({"clerkId": sub}) == 1
    assert await mock_db.patients.count_documents({"userId": user["_id"]}) == 1
    assert user["loginCount"] == 10
    assert await mock_db.clinics.count_documents({"_id": "dentcare-default"}) == 1


@pytest.mark.asyncio
async def test_daily_sequences_resume_after_existing_clinic_numbers(mock_db):
    from app.services.invoice_service import generate_invoice_number
    from app.services.patient_service import generate_patient_id

    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    clinic_id = "clinic-with-legacy-ids"
    await mock_db.patients.insert_one({"clinicId": clinic_id, "patientNumber": f"PT-{today}-0007"})
    await mock_db.invoices.insert_one({"clinicId": clinic_id, "invoiceNumber": f"INV-{today}-0012"})

    assert await generate_patient_id(mock_db, clinic_id) == f"PT-{today}-0008"
    assert await generate_invoice_number(mock_db, clinic_id) == f"INV-{today}-0013"


@pytest.mark.asyncio
async def test_default_clinic_setup_is_idempotent(mock_db):
    from app.database.connection import ensure_default_clinic

    first = await ensure_default_clinic(mock_db)
    second = await ensure_default_clinic(mock_db)
    assert first["_id"] == second["_id"] == "dentcare-default"
    assert await mock_db.clinics.count_documents({"_id": "dentcare-default"}) == 1


@pytest.mark.asyncio
async def test_mongo_indexes_use_async_list_indexes_and_initialize_default_clinic(mock_db):
    from app.database.connection import ensure_default_clinic, ensure_indexes

    await ensure_indexes(mock_db)
    clinic = await ensure_default_clinic(mock_db)

    assert clinic["_id"] == "dentcare-default"
    assert any(
        index.get("key") == {"clerkId": 1} and index.get("unique")
        for index in mock_db.users.indexes
    )
    assert any(
        index.get("key") == {"clinicId": 1, "patientNumber": 1} and index.get("unique")
        for index in mock_db.patients.indexes
    )
    assert any(index.get("key") == {"clerkUserId": 1} and index.get("unique") for index in mock_db.patients.indexes)
    assert any(
        index.get("key") == {"doctorId": 1, "slotDateTime": 1} and index.get("unique")
        for index in mock_db.appointments.indexes
    )
    assert mock_db.services.indexes
    assert mock_db.notifications.indexes
    assert any(index.get("key") == {"eventId": 1} and index.get("unique") for index in mock_db.clerk_webhook_events.indexes)


@pytest.mark.asyncio
async def test_database_dependency_attempts_reconnection_lazily(mock_db, monkeypatch):
    from unittest.mock import AsyncMock
    from app.database import connection

    reconnect = AsyncMock(return_value=mock_db)
    monkeypatch.setattr(connection, "database_ready", False)
    monkeypatch.setattr(connection, "ensure_mongo_connection", reconnect)

    assert await connection.get_database() is mock_db
    reconnect.assert_awaited_once_with()


def test_mongo_connection_failure_log_classifies_dns_without_raw_uri():
    from app.database.diagnostics import classify_mongo_failure

    reason = classify_mongo_failure(Exception("The resolution lifetime expired: DNS operation timed out"))
    assert reason == "dns_error"


def test_mongo_failure_categories_are_stable_and_driver_text_is_not_a_category():
    from app.database.diagnostics import classify_mongo_failure

    assert classify_mongo_failure(Exception("E11000 duplicate key error")) == "unknown"
    assert classify_mongo_failure(Exception("Authentication failed, code 18")) == "authentication_failed"
    assert classify_mongo_failure(Exception("TLS handshake failed")) == "tls_error"
    assert classify_mongo_failure(Exception("Invalid MongoDB URI")) == "configuration_error"


@pytest.mark.asyncio
async def test_mongo_client_is_reused_and_recovers_after_temporary_failure(mock_db, monkeypatch, async_client, caplog):
    import logging
    from pymongo.errors import ConfigurationError
    from app.database import connection

    class FakeAdmin:
        fail_ping = True

        async def command(self, name):
            assert name == "ping"
            if self.fail_ping:
                raise ConfigurationError("Invalid MongoDB URI with hidden credentials")
            return {"ok": 1}

    class FakeClient:
        def __init__(self):
            self.admin = FakeAdmin()

        def __getitem__(self, name):
            assert name == connection.settings.DB_NAME
            return mock_db

        async def close(self):
            return None

    created_clients = []

    def make_client(*args, **kwargs):
        client = FakeClient()
        created_clients.append(client)
        return client

    monkeypatch.setattr(connection, "client", None)
    monkeypatch.setattr(connection, "db", None)
    monkeypatch.setattr(connection, "database_ready", False)
    monkeypatch.setattr(connection, "connection_failure_category", None)
    monkeypatch.setattr(connection, "_next_retry_at", 0.0)
    monkeypatch.setattr(connection, "AsyncMongoClient", make_client)

    with caplog.at_level(logging.ERROR), pytest.raises(RuntimeError):
        await connection.connect_to_mongo()
    assert connection.get_mongo_health_state()["reason"] == "configuration_error"
    assert "hidden credentials" not in caplog.text
    failed_health = await async_client.get("/api/health")
    assert failed_health.status_code == 503
    assert failed_health.json()["reason"] == "configuration_error"
    created_clients[0].admin.fail_ping = False

    await connection.connect_to_mongo()

    assert connection.database_ready is True
    assert connection.get_mongo_health_state()["database"] == "connected"
    assert len(created_clients) == 1
    recovered_health = await async_client.get("/api/health")
    assert recovered_health.status_code == 200
    assert recovered_health.json()["database"] == "connected"


def test_mongo_uri_diagnostic_detects_unencoded_password_without_returning_it():
    from app.database.diagnostics import inspect_mongo_uri

    unsafe = inspect_mongo_uri("mongodb+srv://dentcare:pass@word@cluster.example/dentcare")
    safe = inspect_mongo_uri("mongodb+srv://dentcare:pass%40word@cluster.example/dentcare")

    assert unsafe["unencoded_password_characters"] is True
    assert safe["unencoded_password_characters"] is False


def test_missing_mongodb_uri_does_not_prevent_settings_or_api_startup(monkeypatch):
    from app.core.config import Settings

    monkeypatch.delenv("MONGODB_URI", raising=False)
    monkeypatch.delenv("MONGO_URI", raising=False)
    settings_without_database = Settings(_env_file=None)

    assert settings_without_database.MONGO_URI == ""
    assert settings_without_database.DB_NAME == "dentcare"


@pytest.mark.asyncio
async def test_unhandled_mongo_network_error_returns_safe_503_and_marks_db_unready(monkeypatch, caplog):
    import json
    import logging
    from starlette.requests import Request
    from pymongo.errors import ServerSelectionTimeoutError
    from app.database import connection
    from app.middleware.errors import generic_exception_handler

    monkeypatch.setattr(connection, "database_ready", True)
    monkeypatch.setattr(connection, "connection_failure_category", None)
    request = Request({
        "type": "http",
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": "/api/patients",
        "raw_path": b"/api/patients",
        "query_string": b"",
        "headers": [],
        "client": ("127.0.0.1", 1234),
        "server": ("test", 80),
    })

    with caplog.at_level(logging.ERROR):
        response = await generic_exception_handler(
            request,
            ServerSelectionTimeoutError("mongodb+srv://username:secret@cluster.example timed out"),
        )

    body = json.loads(response.body)
    assert response.status_code == 503
    assert body["success"] is False
    assert "secret" not in response.body.decode().lower()
    assert "secret" not in caplog.text.lower()
    assert connection.database_ready is False
    assert connection.connection_failure_category == "network_timeout"

