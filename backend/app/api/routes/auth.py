import logging

from fastapi import APIRouter, Depends, Request, Response, status, HTTPException
from pymongo.errors import PyMongoError
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database, record_mongo_failure
from app.api.deps import get_current_user
from app.schemas.user import UpdateDetailsSchema
from app.schemas.auth import StaffLoginRequest, UserSyncRequest
from app.services import auth_service
from app.schemas.base import serialize_doc
from app.core.config import settings
from app.core.staff_auth import (
    STAFF_COOKIE_NAME,
    check_login_rate_limit,
    create_staff_access_token,
    staff_cookie_options,
    verify_staff_password,
)
from app.services.record_access import get_linked_patient, clinic_scope

logger = logging.getLogger("dentcare.auth.routes")

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/staff/login", status_code=status.HTTP_200_OK)
async def staff_login(
    body: StaffLoginRequest,
    request: Request,
    response: Response,
    db: AsyncDatabase = Depends(get_database),
):
    """Authenticate a configured staff account and set its HttpOnly session cookie."""
    if len(settings.STAFF_JWT_SECRET) < 32:
        raise HTTPException(status_code=503, detail="Staff sign-in is not configured")
    client_ip = request.client.host if request.client else "unknown"
    check_login_rate_limit(client_ip)
    email = str(body.email).strip().lower()
    try:
        identity = await db.users_staff.find_one({"email": email})
        password = body.password.get_secret_value()
        password_ok = verify_staff_password(password, identity.get("passwordHash") if identity else None)
        user = await db.users.find_one({"_id": identity.get("_id")}) if identity else None
    except PyMongoError as exc:
        record_mongo_failure(exc, "staff_login_lookup")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="DentCare database is temporarily unavailable. Please retry sign-in.",
        ) from None
    if (
        not identity
        or not password_ok
        or not user
        or identity.get("role") != user.get("role")
        or identity.get("role") not in {"administrator", "dentist", "receptionist"}
        or not user.get("isActive", True)
        or user.get("status") in {"suspended", "deactivated"}
    ):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    try:
        token = create_staff_access_token(str(user["_id"]), identity["role"])
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="Staff sign-in is not configured") from exc
    try:
        logged_in_user = await auth_service.record_login(db, user, client_ip, request.headers.get("user-agent"))
    except PyMongoError as exc:
        record_mongo_failure(exc, "staff_login_persist")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="DentCare could not finish sign-in because the database is temporarily unavailable. Please retry.",
        ) from None
    response.set_cookie(value=token, **staff_cookie_options())
    logger.info("staff_login_succeeded role=%s request_id=%s", identity["role"], getattr(request.state, "request_id", "unknown"))
    return {"success": True, "data": serialize_doc(logged_in_user)}


@router.get("/me", status_code=status.HTTP_200_OK)
async def get_me(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    """Resolve, provision, and record the authoritative profile for this login."""
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="DentCare clinic database is currently unavailable. Please retry in a few moments."
        )
    request_id = getattr(request.state, "request_id", "unknown")
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    selected_role = request.headers.get("x-dentcare-selected-role", "").strip().lower()
    if selected_role not in {"patient", "dentist", "receptionist", "administrator", "admin"}:
        selected_role = None
    try:
        user = await auth_service.record_login(
            db,
            current_user,
            client_ip,
            user_agent,
            selected_role=selected_role,
        )
        if getattr(request.state, "auth_type", "patient") == "patient":
            clerk_payload = getattr(request.state, "clerk_payload", {})
            try:
                await auth_service.correct_clerk_role_metadata(
                    db,
                    user,
                    clerk_payload.get("public_metadata") or {},
                    request_id,
                )
            except HTTPException:
                logger.warning("workspace_profile_failed request_id=%s step=clerk_metadata_sync", request_id)
                if user.get("_id"):
                    await db.users.update_one({"_id": user["_id"]}, {"$set": {"clerkMetadataSyncPending": True}})
        return {"success": True, "data": serialize_doc(user)}
    except PyMongoError as exc:
        record_mongo_failure(exc, "login_persist")
        logger.error("workspace_profile_failed request_id=%s step=login_persist exception_type=%s", request_id, type(exc).__name__)
        raise HTTPException(status_code=503, detail="DentCare data is temporarily unavailable. Please retry in a moment.") from exc


@router.post("/sync", status_code=status.HTTP_200_OK)
async def sync_user(
    request: Request,
    body: UserSyncRequest = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    """Compatibility endpoint. Verified identity data is sourced from Clerk/JWT only."""
    return {
        "success": True,
        "message": "User profile is ready",
        "user": current_user
    }


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    request: Request,
    response: Response,
):
    """Clear a staff session cookie; Clerk signs out through its own client."""
    cookie = staff_cookie_options()
    response.delete_cookie(key=STAFF_COOKIE_NAME, path=cookie["path"], secure=cookie["secure"], httponly=True, samesite=cookie["samesite"])
    return {"success": True}


@router.put("/profile", status_code=status.HTTP_200_OK)
@router.put("/updatedetails", status_code=status.HTTP_200_OK, include_in_schema=False)
async def update_profile(
    data: UpdateDetailsSchema,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    """Updates user personal details."""
    response_data = await auth_service.update_user_details(db, current_user["id"], data)
    if current_user.get("role") == "patient" and (data.name is not None or data.phone is not None):
        patient = await get_linked_patient(db, current_user)
        if patient:
            fields = {}
            if data.phone is not None:
                fields["phone"] = data.phone
            if data.name is not None:
                name = data.name.strip()
                first, _, last = name.partition(" ")
                fields.update({"name": name, "firstName": first, "lastName": last})
            await db.patients.update_one(clinic_scope(current_user, {"_id": patient["_id"]}), {"$set": fields})
    return response_data
