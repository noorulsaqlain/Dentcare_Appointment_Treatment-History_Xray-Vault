import pytest
from tests.conftest import create_test_clerk_token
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
    # Create a valid Clerk token to authenticate as dentist
    token = create_test_clerk_token(sub="user_dentist_123")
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
