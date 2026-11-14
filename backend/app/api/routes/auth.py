import logging

from fastapi import APIRouter, Depends, Request, status, HTTPException
from pymongo.errors import PyMongoError
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database, record_mongo_failure
from app.api.deps import get_current_user
from app.schemas.user import UpdateDetailsSchema
from app.schemas.auth import UserSyncRequest
from app.services import auth_service
from app.schemas.base import serialize_doc

logger = logging.getLogger("dentcare.auth.routes")

router = APIRouter(prefix="/auth", tags=["Authentication"])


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
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
):
    """Best-effort logout audit endpoint; Clerk remains responsible for the session."""
    await auth_service.record_logout(
        db,
        current_user,
        request.client.host if request.client else None,
        request.headers.get("user-agent"),
    )
    return {"success": True}


@router.put("/profile", status_code=status.HTTP_200_OK)
@router.put("/updatedetails", status_code=status.HTTP_200_OK, include_in_schema=False)
async def update_profile(
    data: UpdateDetailsSchema,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    """Updates user personal details."""
    return await auth_service.update_user_details(db, current_user["id"], data)
