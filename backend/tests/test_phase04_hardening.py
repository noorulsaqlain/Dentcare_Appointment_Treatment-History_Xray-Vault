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
    config = Settings(
        _env_file=None,
        APP_ENV="production",
        CORS_ORIGINS=["https://frontend.example"],
        CLERK_AUTHORIZED_PARTIES=["http://localhost:5173"],
        XRAY_STORAGE_BACKEND="local",
    )
    assert config.CORS_ORIGINS == ["https://frontend.example"]
    assert config.CLERK_AUTHORIZED_PARTIES == ["https://frontend.example"]
    assert config.XRAY_STORAGE_BACKEND == "mongodb"


def test_vercel_uses_deployment_host_and_persistent_xray_storage(monkeypatch):
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.setenv("VERCEL_URL", "deployment-123.vercel.app")
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", "dentcare.vercel.app")

    config = Settings(_env_file=None)

    assert config.ENVIRONMENT == "production"
    assert config.CORS_ORIGINS == ["https://dentcare.vercel.app"]
    assert config.CLERK_AUTHORIZED_PARTIES == ["https://dentcare.vercel.app"]
    assert config.XRAY_STORAGE_BACKEND == "mongodb"


def test_vercel_runtime_origin_overrides_stale_app_environment_and_auth_allowlist(monkeypatch):
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", "dentcare.vercel.app")
    monkeypatch.setenv("VERCEL_URL", "deployment-123.vercel.app")

    config = Settings(
        _env_file=None,
        APP_ENV="development",
        CORS_ORIGINS=["http://localhost:5173"],
        CLERK_AUTHORIZED_PARTIES=["http://localhost:5173"],
    )

    assert config.ENVIRONMENT == "production"
    assert config.CORS_ORIGINS == ["https://dentcare.vercel.app"]
    assert config.CLERK_AUTHORIZED_PARTIES == ["https://dentcare.vercel.app"]
    assert config.XRAY_STORAGE_BACKEND == "mongodb"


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
