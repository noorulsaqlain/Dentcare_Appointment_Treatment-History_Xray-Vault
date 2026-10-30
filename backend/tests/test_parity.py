import pytest
from app.core.security import verify_password, get_password_hash, create_access_token, decode_access_token
from app.services.appointment_service import calculate_end_time
from datetime import datetime, timezone


def test_password_hashing():
    pwd = "SecurePassword123!"
    hashed = get_password_hash(pwd)
    assert hashed != pwd
    assert verify_password(pwd, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_token_roundtrip():
    token = create_access_token(user_id="60d5ec49f1b2c82e88a12345", role="dentist", clinic_id="60d5ec49f1b2c82e88a67890")
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["id"] == "60d5ec49f1b2c82e88a12345"
    assert payload["role"] == "dentist"
    assert payload["clinicId"] == "60d5ec49f1b2c82e88a67890"
    assert "exp" in payload
    assert "iat" in payload


def test_appointment_end_time_calculation():
    assert calculate_end_time("09:00", 30) == "09:30"
    assert calculate_end_time("10:45", 45) == "11:30"
    assert calculate_end_time("13:15", 15) == "13:30"


@pytest.mark.asyncio
async def test_error_parity_validation_400(async_client):
    """Verifies that invalid requests return 400 Bad Request with Express error shape."""
    response = await async_client.post("/api/auth/login", json={"email": "not-an-email"})
    assert response.status_code == 400
    data = response.json()
    assert data["success"] is False
    assert "error" in data


@pytest.mark.asyncio
async def test_error_parity_unauthorized_401(async_client):
    """Verifies that protected routes without token return 401 with exact Express message."""
    response = await async_client.get("/api/auth/me")
    assert response.status_code == 401
    data = response.json()
    assert data["success"] is False
    assert data["error"] == "Not authorized to access this route"


@pytest.mark.asyncio
async def test_health_check_endpoint(async_client):
    response = await async_client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_ai_fallback_analysis(async_client):
    """Verifies clinical decision support works with fallback without requiring external API key."""
    # Create a valid token to authenticate
    token = create_access_token(user_id="60d5ec49f1b2c82e88a12345", role="dentist")
    headers = {"Authorization": f"Bearer {token}"}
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
