from datetime import datetime, timedelta, timezone
import secrets

import jwt
import pytest
import pytest_asyncio

from app.core.config import settings
from app.core.staff_auth import STAFF_COOKIE_NAME, hash_staff_password, reset_login_attempts, seed_staff_accounts
from tests.conftest import create_test_clerk_token


class StaffTestIdentity:
    def __init__(self, email, password, user_id):
        self.email = email
        self.password = password
        self.id = user_id

    def __repr__(self):
        return "<temporary staff auth fixture>"


def temporary_password():
    return f"{secrets.token_urlsafe(32)}A7!"


@pytest.fixture(autouse=True)
def staff_auth_test_settings(monkeypatch):
    monkeypatch.setattr(settings, "STAFF_JWT_SECRET", secrets.token_urlsafe(48))
    reset_login_attempts()
    yield
    reset_login_attempts()


@pytest_asyncio.fixture
async def staff_admin(mock_db):
    user = await mock_db.users.find_one({"role": "administrator"})
    email = f"admin-{secrets.token_hex(6)}@example.com"
    password = temporary_password()
    await mock_db.users.update_one({"_id": user["_id"]}, {"$set": {"email": email}})
    await mock_db.users_staff.insert_one({
        "_id": user["_id"],
        "email": email,
        "role": "administrator",
        "passwordHash": hash_staff_password(password).decode("utf-8"),
        "isActive": True,
    })
    return StaffTestIdentity(email, password, str(user["_id"]))


@pytest.mark.asyncio
async def test_staff_login_sets_http_only_cookie_and_resolves_profile(async_client, staff_admin):
    response = await async_client.post("/api/auth/staff/login", json={"email": staff_admin.email, "password": staff_admin.password})
    assert response.status_code == 200
    assert response.json()["data"]["role"] == "administrator"
    cookie = response.cookies.get(STAFF_COOKIE_NAME)
    assert cookie
    set_cookie = response.headers["set-cookie"].lower()
    assert "httponly" in set_cookie
    assert "path=/api" in set_cookie
    profile = await async_client.get(
        "/api/auth/me",
        headers={"Origin": "http://localhost:5173", "X-DentCare-Request": "1"},
    )
    assert profile.status_code == 200
    assert profile.json()["data"]["role"] == "administrator"


@pytest.mark.asyncio
async def test_staff_cookie_allows_browser_same_origin_get_without_origin(async_client, staff_admin):
    await async_client.post("/api/auth/staff/login", json={"email": staff_admin.email, "password": staff_admin.password})
    response = await async_client.get(
        "/api/auth/me",
        headers={"Sec-Fetch-Site": "same-origin", "X-DentCare-Request": "1"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["role"] == "administrator"


@pytest.mark.asyncio
async def test_invalid_staff_login_is_generic_and_rate_limited(async_client):
    email = f"missing-{secrets.token_hex(6)}@example.com"
    password = temporary_password()
    statuses = []
    details = []
    for _ in range(5):
        response = await async_client.post("/api/auth/staff/login", json={"email": email, "password": password})
        statuses.append(response.status_code)
        details.append(response.json().get("error") or response.json().get("detail"))
    limited = await async_client.post("/api/auth/staff/login", json={"email": email, "password": password})
    assert statuses == [401] * 5
    assert len(set(details)) == 1
    assert details[0] == "Invalid email or password"
    assert limited.status_code == 429


@pytest.mark.asyncio
async def test_staff_role_guard_rejects_wrong_workspace(async_client, mock_db):
    user = await mock_db.users.find_one({"role": "receptionist"})
    password = temporary_password()
    email = f"reception-{secrets.token_hex(6)}@example.com"
    await mock_db.users.update_one({"_id": user["_id"]}, {"$set": {"email": email}})
    await mock_db.users_staff.insert_one({
        "_id": user["_id"], "email": email, "role": "receptionist",
        "passwordHash": hash_staff_password(password).decode("utf-8"), "isActive": True,
    })
    await async_client.post("/api/auth/staff/login", json={"email": email, "password": password})
    response = await async_client.get(
        "/api/admin/users",
        headers={"Origin": "http://localhost:5173", "X-DentCare-Request": "1"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_staff_cookie_rejects_untrusted_origin(async_client, staff_admin):
    await async_client.post("/api/auth/staff/login", json={"email": staff_admin.email, "password": staff_admin.password})
    response = await async_client.get(
        "/api/auth/me",
        headers={"Origin": "https://untrusted.example", "X-DentCare-Request": "1"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_patient_clerk_identity_stays_patient(async_client):
    token = create_test_clerk_token(sub="user_patient_123", email="patient@dentcare.com", role="patient")
    response = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["data"]["role"] == "patient"


@pytest.mark.asyncio
async def test_expired_and_tampered_staff_jwts_are_rejected(async_client, staff_admin):
    now = datetime.now(timezone.utc)
    expired = jwt.encode({
        "sub": staff_admin.id, "role": "administrator", "typ": "staff",
        "iat": now - timedelta(hours=2), "exp": now - timedelta(hours=1),
    }, settings.STAFF_JWT_SECRET, algorithm="HS256")
    valid = jwt.encode({
        "sub": staff_admin.id, "role": "administrator", "typ": "staff",
        "iat": now, "exp": now + timedelta(hours=1),
    }, settings.STAFF_JWT_SECRET, algorithm="HS256")
    header, payload, signature = valid.split(".")
    tampered = f"{header}.{payload}.{'A' if signature[0] != 'A' else 'B'}{signature[1:]}"
    request_headers = {"Origin": "http://localhost:5173", "X-DentCare-Request": "1"}
    for token in (expired, tampered):
        response = await async_client.get(
            "/api/auth/me",
            headers={**request_headers, "Cookie": f"{STAFF_COOKIE_NAME}={token}"},
        )
        assert response.status_code == 401


@pytest.mark.asyncio
async def test_staff_seed_is_idempotent_and_migrates_legacy_profiles(mock_db, monkeypatch):
    roles = {
        "STAFF_ADMIN_EMAIL": f"admin-{secrets.token_hex(6)}@example.com",
        "STAFF_ADMIN_NAME": "Clinic Admin",
        "STAFF_ADMIN_PASSWORD": temporary_password(),
        "STAFF_RECEPTION_EMAIL": f"reception-{secrets.token_hex(6)}@example.com",
        "STAFF_RECEPTION_NAME": "Clinic Reception",
        "STAFF_RECEPTION_PASSWORD": temporary_password(),
        "STAFF_DOCTOR_EMAIL": f"doctor-{secrets.token_hex(6)}@example.com",
        "STAFF_DOCTOR_NAME": "Dr. Clinic Dentist",
        "STAFF_DOCTOR_PASSWORD": temporary_password(),
        "STAFF_DOCTOR_DEGREE": "BDS",
        "STAFF_DOCTOR_SPECIALIZATION": "Orthodontics",
        "STAFF_DOCTOR_EXPERIENCE_YEARS": 12,
        "STAFF_DOCTOR_CONSULTATION_FEE_PKR": 3000,
        "STAFF_DOCTOR_WEEKLY_TIMINGS": "Weekdays, clinic hours",
        "STAFF_DOCTOR_BIO": "Configured clinic profile.",
        "STAFF_DOCTOR_PHOTO": "/images/login-doctor.webp",
    }
    for key, value in roles.items():
        monkeypatch.setattr(settings, key, value)
    await seed_staff_accounts(mock_db)
    await seed_staff_accounts(mock_db)
    staff = await mock_db.users_staff.find({}).to_list(length=None)
    assert {item["role"] for item in staff} == {"administrator", "receptionist", "dentist"}
    assert len(staff) == 3
    doctor = await mock_db.users.find_one({"email": roles["STAFF_DOCTOR_EMAIL"]})
    assert doctor["degree"] == "BDS"
    assert doctor["experienceYears"] == 12
    assert doctor["consultationFeePKR"] == 3000
    assert "clerkId" not in doctor
    inactive_legacy = await mock_db.users.find_one({"email": "legacy@dentcare.com"})
    assert inactive_legacy["role"] == "legacy_staff"
    assert inactive_legacy["isActive"] is False
