import base64
import hashlib
import hmac
import json
import time

import pytest

from app.core.config import settings


def signed_headers(event_id: str, body: bytes, signing_secret: bytes) -> dict:
    timestamp = str(int(time.time()))
    content = event_id.encode() + b"." + timestamp.encode() + b"." + body
    signature = base64.b64encode(hmac.new(signing_secret, content, hashlib.sha256).digest()).decode()
    return {
        "svix-id": event_id,
        "svix-timestamp": timestamp,
        "svix-signature": f"v1,{signature}",
    }


@pytest.mark.asyncio
async def test_clerk_webhook_signature_provisions_patient_idempotently(async_client, mock_db, monkeypatch):
    signing_secret = b"local-test-webhook-secret"
    monkeypatch.setattr(settings, "CLERK_WEBHOOK_SECRET", "whsec_" + base64.b64encode(signing_secret).decode())
    payload = {
        "type": "user.created",
        "data": {
            "id": "user_webhook_patient_1",
            "first_name": "Webhook",
            "last_name": "Patient",
            "primary_email_address_id": "email_1",
            "email_addresses": [{
                "id": "email_1",
                "email_address": "webhook-patient@example.com",
                "verification": {"status": "verified"},
            }],
        },
    }
    body = json.dumps(payload, separators=(",", ":")).encode()
    headers = signed_headers("msg_webhook_create_1", body, signing_secret)

    first = await async_client.post("/api/webhooks/clerk", content=body, headers=headers)
    second = await async_client.post("/api/webhooks/clerk", content=body, headers=headers)

    assert first.status_code == 200
    assert first.json()["received"] is True
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    user = await mock_db.users.find_one({"clerkId": "user_webhook_patient_1"})
    assert user["role"] == "patient"
    assert user["clinicId"] == "dentcare-default"
    assert await mock_db.patients.count_documents({"userId": user["_id"]}) == 1


@pytest.mark.asyncio
async def test_clerk_webhook_rejects_bad_signature(async_client, monkeypatch):
    monkeypatch.setattr(settings, "CLERK_WEBHOOK_SECRET", "whsec_" + base64.b64encode(b"local-test-secret").decode())
    response = await async_client.post(
        "/api/webhooks/clerk",
        content=b'{"type":"user.created","data":{}}',
        headers={"svix-id": "msg_bad", "svix-timestamp": str(int(time.time())), "svix-signature": "v1,invalid"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_clerk_webhook_does_not_provision_staff_accounts(async_client, mock_db, monkeypatch):
    signing_secret = b"temporary-test-webhook-key"
    monkeypatch.setattr(settings, "CLERK_WEBHOOK_SECRET", "whsec_" + base64.b64encode(signing_secret).decode())
    payload = {
        "type": "user.created",
        "data": {
            "id": "staff-created-in-clerk",
            "first_name": "Legacy",
            "last_name": "Staff",
            "primary_email_address_id": "email_1",
            "email_addresses": [{
                "id": "email_1",
                "email_address": "dentist@dentcare.com",
                "verification": {"status": "verified"},
            }],
        },
    }
    body = json.dumps(payload, separators=(",", ":")).encode()
    response = await async_client.post(
        "/api/webhooks/clerk",
        content=body,
        headers=signed_headers("msg_staff_signup_disabled", body, signing_secret),
    )
    assert response.status_code == 200
    assert response.json()["deferred"] is True
    assert await mock_db.users.find_one({"clerkId": "staff-created-in-clerk"}) is None
