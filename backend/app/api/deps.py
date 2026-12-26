from typing import Optional, Callable, Dict, Any, List
from bson import ObjectId
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pymongo.asynchronous.database import AsyncDatabase
from app.core.clerk import verify_clerk_token
from app.core.staff_auth import STAFF_COOKIE_NAME, STAFF_ROLES, verify_staff_access_token
from app.core.config import settings
from app.database.connection import ensure_mongo_connection, get_database_if_available, record_mongo_operation_failure
from app.repositories import user_repo
from app.services import auth_service
from app.services.audit_service import log_audit_event
from app.services.record_access import get_linked_patient
from app.schemas.base import serialize_doc
from pymongo.errors import PyMongoError
import logging
import asyncio

bearer_scheme = HTTPBearer(auto_error=False)
logger = logging.getLogger("dentcare.auth.workspace")


def normalize_role(role: Optional[str]) -> str:
    """Normalizes role strings (maps 'admin' -> 'administrator')."""
    if not role:
        return "patient"
    r = role.strip().lower()
    if r == "admin":
        return "administrator"
    return r


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Optional[AsyncDatabase] = Depends(get_database_if_available)
) -> Dict[str, Any]:
    """
    Validates Clerk Bearer JWT from Authorization header and retrieves
    the active user record from MongoDB (single source of truth).

    If the user has authenticated with Clerk for the first time,
    automatically provisions their user profile in MongoDB with role='patient'.
    """
    request_id = getattr(request.state, "request_id", "unknown")

    # Staff use a server-signed HttpOnly cookie. Prefer it when present, even if
    # the same browser also has a Clerk patient session.
    staff_token = request.cookies.get(STAFF_COOKIE_NAME)
    if staff_token:
        if request.headers.get("x-dentcare-request") != "1":
            raise HTTPException(status_code=403, detail="This request could not be verified")
        origin = request.headers.get("origin")
        allowed_origins = settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else [settings.CORS_ORIGINS]
        fetch_site = request.headers.get("sec-fetch-site")
        # Browsers omit Origin on same-origin GET/HEAD requests. Require
        # same-origin fetch metadata when Origin is absent, and validate any
        # supplied Origin strictly for writes and cross-origin requests.
        if (origin and origin not in allowed_origins) or (not origin and fetch_site != "same-origin"):
            raise HTTPException(status_code=403, detail="This request could not be verified")
        payload = verify_staff_access_token(staff_token)
        if db is None:
            db = await ensure_mongo_connection()
        if db is None:
            raise HTTPException(status_code=503, detail="DentCare data is temporarily unavailable. Please retry in a moment.")
        try:
            staff_identity, user = await asyncio.gather(
                db.users_staff.find_one({"_id": ObjectId(payload["sub"])}, {"role": 1, "passwordUpdatedAt": 1}),
                db.users.find_one({"_id": ObjectId(payload["sub"])}),
            )
        except PyMongoError as exc:
            record_mongo_operation_failure(exc, "staff_user_lookup")
            raise HTTPException(status_code=503, detail="DentCare data is temporarily unavailable. Please retry in a moment.") from None
        if (
            not staff_identity
            or not user
            or staff_identity.get("role") != payload.get("role")
            or user.get("role") != payload.get("role")
            or payload.get("role") not in STAFF_ROLES
        ):
            raise HTTPException(status_code=401, detail="Your session is invalid or expired. Please sign in again.")
        password_updated_at = staff_identity.get("passwordUpdatedAt")
        if password_updated_at and float(payload.get("iat", 0)) < password_updated_at.timestamp():
            raise HTTPException(status_code=401, detail="Your session ended after a password reset. Please sign in again.")
        if not user.get("isActive", True) or user.get("status") in {"suspended", "deactivated"}:
            raise HTTPException(status_code=403, detail="This DentCare account is inactive. Contact your clinic administrator.")
        request.state.auth_type = "staff"
        return serialize_doc(user)

    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authorized to access this route"
        )

    token = credentials.credentials
    # 1. Verify token signature, expiration, issuer, and azp with Clerk JWKS
    try:
        payload = verify_clerk_token(token, request_id=request_id)
        request.state.clerk_payload = payload
    except HTTPException as exc:
        logger.warning(
            "workspace_profile_failed request_id=%s step=clerk_token status=%s error_type=%s",
            request_id, exc.status_code, type(exc).__name__,
        )
        raise
    clerk_id = payload.get("sub")
    if not clerk_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authorized to access this route"
        )

    if db is None:
        db = await ensure_mongo_connection()
        if db is None:
            logger.error(
                "workspace_profile_failed request_id=%s step=database status=503 reason=%s",
                request_id,
                "database_unavailable",
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="DentCare data is temporarily unavailable. Please retry in a moment.",
            )

    try:
        # 2. Lookup and idempotently provision the Mongo application identity.
        user = await user_repo.get_user_by_clerk_id(db, clerk_id)
        if not user or not user.get("clinicId") or not user.get("status"):
            client_ip = request.client.host if request.client else None
            user_agent = request.headers.get("user-agent")
            user = await auth_service.sync_clerk_user(
                db=db,
                clerk_id=clerk_id,
                clerk_payload=payload,
                client_ip=client_ip,
                user_agent=user_agent,
            )
    except HTTPException as exc:
        logger.warning(
            "workspace_profile_failed request_id=%s step=user_provisioning status=%s error_type=%s",
            request_id, exc.status_code, type(exc).__name__,
        )
        raise
    except PyMongoError as exc:
        record_mongo_operation_failure(exc, "workspace_user_lookup")
        logger.error(
            "workspace_profile_failed request_id=%s step=mongo_user_lookup exception_type=%s",
            request_id, type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="DentCare data is temporarily unavailable. Please retry in a moment.",
        ) from exc
    except Exception as exc:
        logger.error(
            "workspace_profile_failed request_id=%s step=user_provisioning exception_type=%s",
            request_id, type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="DentCare could not complete your workspace setup. Please retry.",
        ) from exc

    # 3. Check account active status
    if not user.get("isActive", True) or user.get("status") in ["suspended", "deactivated"]:
        logger.warning("workspace_profile_denied request_id=%s step=active_status status=403", request_id)
        await log_audit_event(
            db=db,
            action="DENIED_LOGIN",
            entity="User",
            entity_id=str(user.get("_id") or user.get("id") or ""),
            user=user,
            details={"reason": "inactive_account"},
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This DentCare account is inactive. Contact your clinic administrator.",
        )

    serialized = serialize_doc(user)
    # Ensure role is normalized
    serialized["role"] = normalize_role(serialized.get("role"))
    if serialized["role"] in STAFF_ROLES:
        raise HTTPException(status_code=403, detail="Staff accounts must use the DentCare staff sign-in form")
    if serialized["role"] == "patient":
        patient = await get_linked_patient(db, user)
        if not patient:
            patient = await auth_service.ensure_patient_record(db, user)
        serialized["patientId"] = str(patient.get("_id")) if patient and patient.get("_id") else None
    request.state.auth_type = "patient"
    return serialized


def require_roles(*allowed_roles: str) -> Callable:
    """
    Enforces RBAC role checks with Option A roles.
    Allowed roles: 'administrator', 'dentist', 'receptionist', 'patient'
    (Also accepts 'admin' as an alias for 'administrator').

    Returns 403: 'User role <role> is not authorized to access this route'
    """
    normalized_allowed = {normalize_role(r) for r in allowed_roles}
    # Also support 'admin' in allowed list if 'administrator' is present
    if "administrator" in normalized_allowed:
        normalized_allowed.add("admin")

    async def role_checker(
        request: Request,
        current_user: Dict[str, Any] = Depends(get_current_user),
        db: Optional[AsyncDatabase] = Depends(get_database_if_available),
    ) -> Dict[str, Any]:
        user_role = normalize_role(current_user.get("role", ""))
        if user_role not in normalized_allowed and current_user.get("role") not in normalized_allowed:
            request_id = getattr(request.state, "request_id", "unknown")
            logger.warning(
                "workspace_profile_denied request_id=%s step=role_authorization role=%s",
                request_id,
                user_role,
            )
            if db is not None:
                await log_audit_event(
                    db=db,
                    action="DENIED_ACCESS",
                    entity="Route",
                    entity_id=request.url.path,
                    user=current_user,
                    details={"reason": "role_not_allowed", "method": request.method},
                    ip_address=request.client.host if request.client else None,
                    user_agent=request.headers.get("user-agent"),
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User role {current_user.get('role', user_role)} is not authorized to access this route"
            )
        return current_user

    return role_checker


def require_same_clinic(resource_clinic_id: Optional[str], current_user: Dict[str, Any]) -> None:
    """
    Enforces multi-tenant clinic isolation.
    Every role, including clinic administrators, is limited to its assigned clinic.
    """
    user_clinic_id = current_user.get("clinicId")
    if not user_clinic_id or str(user_clinic_id) != str(resource_clinic_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: cross-clinic access is forbidden"
        )
