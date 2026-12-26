import base64
import hashlib
import hmac
import json
import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, Depends
from pymongo.errors import DuplicateKeyError, PyMongoError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import settings
from app.database.connection import get_database
from app.services import auth_service
from app.services.audit_service import log_audit_event
from app.repositories import user_repo

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])
logger = logging.getLogger("dentcare.clerk.webhook")


def _verify_svix_signature(raw_body: bytes, request: Request) -> bool:
    secret = settings.CLERK_WEBHOOK_SECRET
    message_id = request.headers.get("svix-id", "")
    timestamp = request.headers.get("svix-timestamp", "")
    signatures = request.headers.get("svix-signature", "")
    if not secret or not message_id or not timestamp or not signatures:
        return False
    try:
        numeric_timestamp = int(timestamp)
        if abs(time.time() - numeric_timestamp) > 300:
            return False
        secret_value = secret.removeprefix("whsec_")
        signing_key = base64.b64decode(secret_value, validate=True)
    except (ValueError, base64.binascii.Error):
        return False
    signed_content = message_id.encode("utf-8") + b"." + timestamp.encode("utf-8") + b"." + raw_body
    digest = hmac.new(signing_key, signed_content, hashlib.sha256).digest()
    expected = base64.b64encode(digest).decode("ascii")
    return any(
        hmac.compare_digest(signature.split(",", 1)[1], expected)
        for signature in signatures.split()
        if signature.startswith("v1,") and "," in signature
    )


def _profile_from_webhook(data: dict) -> dict:
    addresses = data.get("email_addresses") or []
    primary_id = data.get("primary_email_address_id")
    primary = next((item for item in addresses if item.get("id") == primary_id), None)
    if primary is None and addresses:
        primary = addresses[0]
    verification = (primary or {}).get("verification") or {}
    first_name = data.get("first_name") or ""
    last_name = data.get("last_name") or ""
    email = (primary or {}).get("email_address")
    return {
        "sub": data.get("id"),
        "email": email,
        "email_verified": verification.get("status") == "verified",
        "first_name": first_name,
        "last_name": last_name,
        "name": f"{first_name} {last_name}".strip(),
        "picture": data.get("image_url"),
        "public_metadata": data.get("public_metadata") or {},
    }


@router.post("/clerk")
async def clerk_webhook(request: Request, db: AsyncDatabase = Depends(get_database)):
    request_id = getattr(request.state, "request_id", "unknown")
    if not settings.CLERK_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="Clerk webhook verification is not configured.")
    raw_body = await request.body()
    if not _verify_svix_signature(raw_body, request):
        logger.warning("clerk_webhook_rejected request_id=%s step=signature", request_id)
        raise HTTPException(status_code=401, detail="Invalid Clerk webhook signature.")
    try:
        payload = json.loads(raw_body)
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook payload.") from exc

    event_id = request.headers.get("svix-id")
    event_type = payload.get("type")
    event_data = payload.get("data") or {}
    if not event_id or not isinstance(event_type, str) or not isinstance(event_data, dict):
        raise HTTPException(status_code=400, detail="Invalid webhook event.")

    try:
        if await db.clerk_webhook_events.find_one({"eventId": event_id}):
            return {"success": True, "duplicate": True}

        clerk_id = event_data.get("id")
        deferred = False
        if event_type in {"user.created", "user.updated"} and clerk_id:
            profile = _profile_from_webhook(event_data)
            invited_record = await user_repo.get_user_by_email(db, profile.get("email") or "")
            invited_role = str((invited_record or {}).get("role") or "").strip().lower()
            if invited_role in {"administrator", "admin", "dentist", "receptionist"}:
                deferred = True
                logger.info("clerk_webhook_deferred request_id=%s step=staff_auth_managed_by_backend", request_id)
            elif profile.get("email_verified") is not True and invited_record and not invited_record.get("clerkId"):
                deferred = True
                logger.info("clerk_webhook_deferred request_id=%s step=email_verification", request_id)
            else:
                user = await auth_service.sync_clerk_user(
                    db,
                    clerk_id,
                    clerk_payload=profile,
                    force_profile_update=True,
                )
                public_metadata = profile.get("public_metadata") or {}
                try:
                    await auth_service.correct_clerk_role_metadata(db, user, public_metadata, request_id)
                except HTTPException:
                    logger.warning("clerk_webhook_metadata_sync_pending request_id=%s step=role_metadata", request_id)
        elif event_type == "user.deleted" and clerk_id:
            user = await user_repo.get_user_by_clerk_id(db, clerk_id)
            if user:
                await db.users.update_one(
                    {"_id": user["_id"]},
                    {"$set": {"isActive": False, "status": "deactivated", "deletedAt": datetime.now(timezone.utc), "updatedAt": datetime.now(timezone.utc)}},
                )
                user["isActive"] = False
                user["status"] = "deactivated"
                await log_audit_event(
                    db=db,
                    action="DEACTIVATE_USER",
                    entity="User",
                    entity_id=str(user["_id"]),
                    user=user,
                    details={"source": "clerk_user_deleted_webhook"},
                    ip_address=request.client.host if request.client else None,
                    user_agent=request.headers.get("user-agent"),
                )

        await db.clerk_webhook_events.insert_one({
            "eventId": event_id,
            "eventType": event_type,
            "receivedAt": datetime.now(timezone.utc),
        })
        return {"success": True, "received": True, "deferred": deferred}
    except DuplicateKeyError:
        return {"success": True, "duplicate": True}
    except HTTPException:
        raise
    except PyMongoError as exc:
        logger.error("clerk_webhook_failed request_id=%s step=database exception_type=%s", request_id, type(exc).__name__)
        raise HTTPException(status_code=503, detail="DentCare data is temporarily unavailable. Clerk will retry this event.") from exc
    except Exception as exc:
        logger.error("clerk_webhook_failed request_id=%s step=processing exception_type=%s", request_id, type(exc).__name__)
        raise HTTPException(status_code=500, detail="The Clerk event could not be processed. Please retry.") from exc
