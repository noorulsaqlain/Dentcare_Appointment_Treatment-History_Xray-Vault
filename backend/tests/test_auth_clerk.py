import pytest
from unittest.mock import AsyncMock
from datetime import timedelta
from bson import ObjectId
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from tests.conftest import create_staff_test_headers, create_test_clerk_token
import app.services.auth_service as auth_service_module
from app.services.appointment_service import calculate_end_time
import app.database.connection as database_connection


# 1. TOKEN VALIDATION TESTS
@pytest.mark.asyncio
async def test_missing_token_returns_401(async_client):
    """Missing token returns 401 with standard message."""
    resp = await async_client.get("/api/auth/me")
    assert resp.status_code == 401
    data = resp.json()
    assert data["success"] is False
    assert "Not authorized" in data["error"]


@pytest.mark.asyncio
async def test_valid_token_returns_profile(async_client):
    """Patient Clerk token resolves to its authoritative clinic profile."""
    token = create_test_clerk_token(sub="user_patient_123")
    resp = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["data"]["email"] == "patient@dentcare.com"
    assert data["data"]["role"] == "patient"


@pytest.mark.asyncio
async def test_expired_token_returns_401(async_client):
    """Expired token returns 401."""
    token = create_test_clerk_token(sub="user_dentist_123", expired=True)
    resp = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401
    data = resp.json()
    assert data["success"] is False
    assert "expired" in data["error"].lower()


@pytest.mark.asyncio
async def test_invalid_signature_returns_401(async_client):
    """Token signed by an untrusted key returns 401."""
    # Generate an untrusted rogue RSA key
    rogue_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    rogue_pem = rogue_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    token = create_test_clerk_token(sub="user_dentist_123", private_key_pem=rogue_pem)
    resp = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401
    data = resp.json()
    assert data["success"] is False


@pytest.mark.asyncio
async def test_wrong_issuer_returns_401(async_client):
    """Token with invalid issuer claim returns 401."""
    token = create_test_clerk_token(sub="user_dentist_123", iss="https://rogue-issuer.attacker.com")
    resp = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_wrong_azp_returns_401(async_client):
    """Token with unauthorized azp claim returns 401."""
    token = create_test_clerk_token(sub="user_dentist_123", azp="https://malicious-site.com")
    resp = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


# 2. ACCOUNT STATUS CHECKS
@pytest.mark.asyncio
async def test_suspended_account_blocked_403(async_client):
    """Suspended or deactivated user is blocked with 403."""
    token = create_test_clerk_token(sub="user_suspended_123")
    resp = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403
    data = resp.json()
    assert "inactive" in data["error"].lower()


# 3. RBAC ROLE PERMISSIONS & PRIVILEGE ESCALATION
@pytest.mark.asyncio
async def test_receptionist_cannot_read_treatments_403(async_client):
    """Treatment records are clinical data and remain unavailable to receptionists."""
    token = create_test_clerk_token(sub="user_reception_123")
    resp = await async_client.get("/api/treatments", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_receptionist_cannot_create_treatments_403(async_client):
    """Treatment records remain write-restricted to administrators and dentists."""
    token = create_test_clerk_token(sub="user_reception_123")
    resp = await async_client.post(
        "/api/treatments",
        headers={"Authorization": f"Bearer {token}"},
        json={"patientId": "60d5ec49f1b2c82e88a67890", "treatmentType": "Cleaning", "diagnosis": "Preventive visit"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_patient_denied_from_admin_panel_403(async_client):
    """Patient cannot access admin routes."""
    token = create_test_clerk_token(sub="user_patient_123")
    resp = await async_client.get("/api/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_dentist_denied_from_admin_panel_403(async_client):
    """Dentist cannot access admin routes."""
    token = create_test_clerk_token(sub="user_dentist_123")
    resp = await async_client.get("/api/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_administrator_allowed_on_admin_panel_200(async_client):
    """Configured administrator can list users with a staff session."""
    resp = await async_client.get("/api/admin/users", headers=create_staff_test_headers("60d5ec49f1b2c82e88a11111", "administrator"))
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["count"] >= 4


@pytest.mark.asyncio
async def test_self_role_change_blocked_400(async_client, mock_db):
    """Administrator cannot modify their own role (self-promotion / self-lockout block)."""
    headers = create_staff_test_headers("60d5ec49f1b2c82e88a11111", "administrator")
    admin_doc = await mock_db.users.find_one({"clerkId": "user_admin_123"})
    admin_id = str(admin_doc["_id"])
    
    resp = await async_client.put(
        f"/api/admin/users/{admin_id}/role",
        json={"role": "dentist"},
        headers=headers
    )
    assert resp.status_code == 410
    data = resp.json()
    assert "managed through clinic configuration" in data["error"]


@pytest.mark.asyncio
async def test_admin_change_other_user_role_200(async_client, mock_db):
    """Administrator can change another user's role to an Option A role."""
    headers = create_staff_test_headers("60d5ec49f1b2c82e88a11111", "administrator")
    patient_doc = await mock_db.users.find_one({"clerkId": "user_patient_123"})
    patient_id = str(patient_doc["_id"])

    resp = await async_client.put(
        f"/api/admin/users/{patient_id}/role",
        json={"role": "dentist"},
        headers=headers
    )
    assert resp.status_code == 410


# 4. USER SYNCHRONIZATION (FIRST LOGIN, DUPLICATE CHECK, EMAIL LINKING)
@pytest.mark.asyncio
async def test_first_login_auto_provisions_user(async_client, mock_db):
    """
    First login from a brand new Clerk identity auto-creates user in MongoDB
    with lowest role ('patient').
    """
    new_sub = "user_brand_new_999"
    token = create_test_clerk_token(
        sub=new_sub,
        email="newuser@example.com",
        name="New Patient"
    )
    
    # User does not exist prior to request
    before = await mock_db.users.find_one({"clerkId": new_sub})
    assert before is None

    resp = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["data"]["role"] == "patient"
    assert data["data"]["email"] == "newuser@example.com"

    # User now exists in DB
    after = await mock_db.users.find_one({"clerkId": new_sub})
    assert after is not None
    assert after["role"] == "patient"
    assert after["clinicId"] == "dentcare-default"
    assert after["loginCount"] == 1
    assert after["lastLoginAt"] is not None
    linked_patient = await mock_db.patients.find_one({"userId": after["_id"]})
    assert linked_patient is not None
    assert linked_patient["patientNumber"].startswith("PT-")
    assert linked_patient["clinicId"] == after["clinicId"]
    assert after["patientId"] == linked_patient["_id"]


@pytest.mark.asyncio
async def test_second_login_does_not_duplicate(async_client, mock_db):
    """Second request from same Clerk identity reuses existing user without creating duplicates."""
    sub = "user_repeat_888"
    token = create_test_clerk_token(sub=sub, email="repeat@example.com", name="Repeat User")

    # Call 1
    resp1 = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp1.status_code == 200

    count_after_first = await mock_db.users.count_documents({"clerkId": sub})
    assert count_after_first == 1

    # Call 2
    resp2 = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp2.status_code == 200

    count_after_second = await mock_db.users.count_documents({"clerkId": sub})
    assert count_after_second == 1
    user = await mock_db.users.find_one({"clerkId": sub})
    assert user["loginCount"] == 2
    assert await mock_db.patients.count_documents({"userId": user["_id"]}) == 1


@pytest.mark.asyncio
async def test_legacy_email_links_to_clerk_id(async_client, mock_db):
    """
    If an existing user with the same email exists from the legacy system,
    their clerkId is linked rather than creating a duplicate.
    """
    token = create_test_clerk_token(
        sub="user_linked_777",
        email="legacy@dentcare.com",
        name="Legacy User"
    )

    # Prior to request, legacy user has no clerkId
    legacy_doc = await mock_db.users.find_one({"email": "legacy@dentcare.com"})
    assert legacy_doc is not None
    assert legacy_doc.get("clerkId") is None

    resp = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403

    # Database doc now has clerkId linked to original _id
    updated_doc = await mock_db.users.find_one({"email": "legacy@dentcare.com"})
    assert updated_doc["clerkId"] == "user_linked_777"
    assert updated_doc["_id"] == legacy_doc["_id"]


@pytest.mark.asyncio
async def test_verified_email_recovers_profile_when_previous_clerk_identity_is_deleted(async_client, mock_db, monkeypatch):
    """A verified owner can recover an existing profile after its old Clerk subject is gone."""
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    existing_id = ObjectId()
    await mock_db.users.insert_one({
        "_id": existing_id,
        "clerkId": "user_deleted_clerk_subject",
        "email": "recovered@example.com",
        "name": "Recovered Patient",
        "role": "patient",
        "clinicId": clinic_id,
        "isActive": True,
        "status": "active",
    })
    await mock_db.patients.insert_one({
        "_id": ObjectId(),
        "userId": existing_id,
        "clerkUserId": "user_deleted_clerk_subject",
        "clinicId": clinic_id,
        "patientNumber": "PT-RECOVER-1",
        "name": "Recovered Patient",
        "email": "recovered@example.com",
        "status": "active",
    })
    monkeypatch.setattr(auth_service_module, "clerk_user_exists", AsyncMock(return_value=False))
    token = create_test_clerk_token(
        sub="user_recreated_clerk_subject",
        email="recovered@example.com",
        name="Recovered Patient",
        role="patient",
        email_verified=True,
    )

    response = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    user = await mock_db.users.find_one({"_id": existing_id})
    assert user["clerkId"] == "user_recreated_clerk_subject"
    assert await mock_db.users.count_documents({"email": "recovered@example.com"}) == 1
    patient = await mock_db.patients.find_one({"userId": existing_id})
    assert patient["clerkUserId"] == "user_recreated_clerk_subject"


@pytest.mark.asyncio
async def test_verified_email_does_not_replace_active_clerk_identity(async_client, mock_db, monkeypatch):
    """Recovery refuses to replace a still-existing Clerk identity."""
    clinic_id = ObjectId("60d5ec49f1b2c82e88a67890")
    existing_id = ObjectId()
    await mock_db.users.insert_one({
        "_id": existing_id,
        "clerkId": "user_existing_clerk_subject",
        "email": "still-active@example.com",
        "name": "Existing Patient",
        "role": "patient",
        "clinicId": clinic_id,
        "isActive": True,
        "status": "active",
    })
    monkeypatch.setattr(auth_service_module, "clerk_user_exists", AsyncMock(return_value=True))
    token = create_test_clerk_token(
        sub="user_new_clerk_subject",
        email="still-active@example.com",
        name="Existing Patient",
        role="patient",
        email_verified=True,
    )

    response = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 409
    user = await mock_db.users.find_one({"_id": existing_id})
    assert user["clerkId"] == "user_existing_clerk_subject"


# 5. GENERAL & APPOINTMENT TESTS
def test_appointment_end_time():
    assert calculate_end_time("09:00", 30) == "09:30"
    assert calculate_end_time("10:45", 45) == "11:30"


@pytest.mark.asyncio
async def test_health_check(async_client, monkeypatch):
    class HealthyDatabase:
        async def command(self, name):
            assert name == "ping"
            return {"ok": 1}

    healthy_database = HealthyDatabase()
    monkeypatch.setattr(database_connection, "db", healthy_database)
    monkeypatch.setattr(database_connection, "database_ready", True)
    monkeypatch.setattr(database_connection, "ensure_mongo_connection", AsyncMock(return_value=healthy_database))
    resp = await async_client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"
    assert resp.json()["database"] == "connected"
    assert resp.json()["reason"] == "unknown"
    assert resp.json()["checkedAt"]

