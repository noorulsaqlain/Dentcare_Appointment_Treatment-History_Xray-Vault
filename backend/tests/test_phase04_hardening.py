import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.rate_limits import limiter
from tests.conftest import create_staff_test_headers


@pytest.mark.parametrize(
    "origins",
    [
        ["*"],
        ["http://frontend.example"],
        ["https://frontend.example", "https://other.example"],
        ["https://frontend.example/app"],
        ["https://frontend.example/"],
    ],
)
def test_production_cors_rejects_wildcard_insecure_or_multiple_origins(origins):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, APP_ENV="production", CORS_ORIGINS=origins)


def test_production_cors_accepts_one_exact_https_frontend_origin():
    config = Settings(_env_file=None, APP_ENV="production", CORS_ORIGINS=["https://frontend.example"])
    assert config.CORS_ORIGINS == ["https://frontend.example"]


@pytest.mark.asyncio
async def test_request_body_limit_returns_structured_413_with_security_headers(async_client):
    response = await async_client.post(
        "/api/request-size-probe",
        content=b"x" * (2 * 1024 * 1024 + 1),
        headers={"content-type": "application/octet-stream"},
    )
    assert response.status_code == 413
    assert response.json()["code"] == "REQUEST_TOO_LARGE"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-request-id"]


@pytest.mark.asyncio
async def test_xray_upload_rate_limit_blocks_the_eleventh_request(async_client):
    limiter.reset()
    headers = create_staff_test_headers("60d5ec49f1b2c82e88a22222", "dentist")
    responses = []
    try:
        for _ in range(11):
            responses.append(await async_client.post(
                "/api/xrays/upload",
                data={"patientId": "invalid"},
                files={"file": ("scan.txt", b"not-an-image", "text/plain")},
                headers=headers,
            ))
    finally:
        limiter.reset()

    assert all(response.status_code == 400 for response in responses[:10])
    assert responses[-1].status_code == 429
