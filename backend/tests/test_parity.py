import pytest
from unittest.mock import AsyncMock
from tests.conftest import create_staff_test_headers, create_test_clerk_token
from app.services.appointment_service import calculate_end_time
import app.database.connection as database_connection


def test_appointment_end_time_calculation():
    assert calculate_end_time("09:00", 30) == "09:30"
    assert calculate_end_time("10:45", 45) == "11:30"
    assert calculate_end_time("13:15", 15) == "13:30"


@pytest.mark.asyncio
async def test_error_parity_unauthorized_401(async_client):
    """Verifies that protected routes without token return 401 with standard error shape."""
    response = await async_client.get("/api/auth/me")
    assert response.status_code == 401
    data = response.json()
    assert data["success"] is False
    assert data["error"] == "Not authorized to access this route"
    assert data["detail"] == data["error"]
    assert data["code"] == "HTTP_401"


@pytest.mark.asyncio
async def test_health_check_endpoint(async_client, monkeypatch):
    from unittest.mock import AsyncMock

    monkeypatch.setattr(database_connection, "db", None)
    monkeypatch.setattr(database_connection, "database_ready", False)
    monkeypatch.setattr(database_connection, "connection_failure_category", "dns_error")
    monkeypatch.setattr(database_connection, "ensure_mongo_connection", AsyncMock(return_value=None))
    response = await async_client.get("/api/health")
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "unhealthy"
    assert data["database"] == "unavailable"
    assert data["reason"] == "dns_error"
    assert data["checkedAt"]
    assert set(data) == {"status", "database", "reason", "checkedAt"}


@pytest.mark.asyncio
async def test_ai_fallback_analysis(async_client):
    """Verifies clinical decision support works with fallback without requiring external API key."""
    patient_token = create_test_clerk_token(sub="user_ai_patient_test", email="ai-patient@test.com", role="patient")
    headers = {"Authorization": f"Bearer {patient_token}"}
    response = await async_client.post(
        "/api/ai/analyze-symptoms",
        json={"symptoms": "severe toothache with gum swelling and fever"},
        headers=headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "analysis" in data
    assert data["analysis"]["urgencyLevel"] in ["emergency", "high", "medium", "low"]
    assert len(data["analysis"]["potentialConditions"]) > 0
    assert "disclaimer" in data["analysis"]


@pytest.mark.asyncio
async def test_ai_assistant_is_patient_only(async_client, mock_db):
    dentist = await mock_db.users.find_one({"role": "dentist"})
    response = await async_client.post(
        "/api/ai/analyze-symptoms",
        json={"symptoms": "tooth sensitivity"},
        headers=create_staff_test_headers(str(dentist["_id"]), "dentist"),
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_patient_xray_review_sends_image_to_live_provider_contract(async_client, monkeypatch):
    from app.api.routes import ai as ai_routes
    from base64 import b64decode

    png = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII=")
    monkeypatch.setattr(
        ai_routes.gemini_client,
        "generate_xray_review",
        AsyncMock(return_value='{"imageQuality":"adequate","observations":["test"],"possibleConcerns":[],"recommendedFollowUp":[],"limitations":[]}'),
    )
    token = create_test_clerk_token(sub="user_xray_review_patient", email="xray-patient@test.com", role="patient")
    response = await async_client.post(
        "/api/ai/interpret-xray",
        data={"teeth_numbers": "14", "clinical_notes": "test context"},
        files={"file": ("review.png", png, "image/png")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["source"] == "ai-assisted"
    assert response.json()["data"]["imageQuality"] == "adequate"
    ai_routes.gemini_client.generate_xray_review.assert_awaited_once()


@pytest.mark.asyncio
async def test_patient_xray_review_rejects_non_image_upload(async_client):
    token = create_test_clerk_token(sub="user_xray_invalid_patient", email="xray-invalid@test.com", role="patient")
    response = await async_client.post(
        "/api/ai/interpret-xray",
        files={"file": ("notes.txt", b"not an image", "text/plain")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 415
