from typing import Optional, Dict, Any, Literal
import re
import httpx
from bson import ObjectId
from fastapi import APIRouter, Depends, Request, status, HTTPException, Query
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import require_roles, normalize_role
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event
from app.services.record_access import clinic_scope
from datetime import datetime, timezone
from pydantic import BaseModel, EmailStr, Field
from app.core.config import settings
from app.core.clerk import update_clerk_public_metadata

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_roles("administrator"))])

VALID_ROLES = {"administrator", "dentist", "receptionist", "patient"}


class UpdateRoleSchema(BaseModel):
    role: str = Field(..., description="Target role: administrator, dentist, receptionist, or patient")


class InviteUserSchema(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    role: Literal["administrator", "dentist", "receptionist"]


class UserStatusSchema(BaseModel):
    isActive: bool


@router.get("/users", status_code=status.HTTP_200_OK)
async def list_users(
    current_user: dict = Depends(require_roles("administrator")),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None, max_length=120),
    role: Optional[str] = Query(None),
    status_filter: Optional[Literal["active", "inactive"]] = Query(None, alias="status"),
    sort_by: Literal["name", "email", "role", "createdAt"] = Query("createdAt"),
    order: Literal["asc", "desc"] = Query("desc"),
    db: AsyncDatabase = Depends(get_database)
):
    filter_parts: list[Dict[str, Any]] = [clinic_scope(current_user)]
    if search and search.strip():
        term = re.escape(search.strip())
        filter_parts.append({"$or": [{field: {"$regex": term, "$options": "i"}} for field in ("name", "email", "phone")]})
    if role:
        normalized = normalize_role(role)
        if normalized not in VALID_ROLES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown user role")
        filter_parts.append({"role": {"$in": [normalized, "admin"]} if normalized == "administrator" else normalized})
    if status_filter == "active":
        filter_parts.append({"isActive": {"$ne": False}})
        filter_parts.append({"status": {"$nin": ["deactivated", "suspended"]}})
    elif status_filter == "inactive":
        filter_parts.append({"$or": [
            {"isActive": False},
            {"status": {"$in": ["deactivated", "suspended"]}}
        ]})
    filters: Dict[str, Any] = {"$and": filter_parts} if len(filter_parts) > 1 else filter_parts[0] if filter_parts else {}
    total = await db.users.count_documents(filters)
    cursor = db.users.find(filters, {"password": 0}).sort(sort_by, 1 if order == "asc" else -1).skip((page - 1) * limit).limit(limit)
    users = await cursor.to_list(length=limit)
    serialized = [serialize_doc(u) for u in users]
    return {
        "success": True,
        "count": len(serialized),
        "pagination": {
            "page": page,
            "limit": limit,
            "totalPages": (total + limit - 1) // limit,
            "total": total
        },
        "data": serialized
    }


@router.post("/users/invitations", status_code=status.HTTP_201_CREATED)
async def invite_user(
    data: InviteUserSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_database)
):
    if not settings.CLERK_SECRET_KEY:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Staff invitations are not configured")

    email = data.email.strip().lower()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A DentCare account already uses this email")

    clinic_id = current_user.get("clinicId")
    if not clinic_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account is not assigned to a clinic")

    name = data.name.strip()
    name_parts = name.split(maxsplit=1)
    invited_user = {
        "name": name, "fullName": name,
        "firstName": name_parts[0], "lastName": name_parts[1] if len(name_parts) > 1 else "",
        "email": email, "emailVerified": False, "role": data.role,
        "phone": "", "specialization": "", "avatar": "default-avatar.png",
        "avatarUrl": "default-avatar.png", "clinicId": clinic_id,
        "createdBy": ObjectId(current_user["id"]) if ObjectId.is_valid(current_user.get("id", "")) else None,
        "isActive": True, "status": "active", "loginCount": 0,
        "createdAt": datetime.now(timezone.utc), "updatedAt": datetime.now(timezone.utc),
    }
    try:
        inserted = await db.users.insert_one(invited_user)
    except Exception as exc:
        if await db.users.find_one({"email": email}):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A DentCare account already uses this email") from exc
        raise

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            clerk_response = await client.post(
                "https://api.clerk.com/v1/invitations",
                headers={"Authorization": f"Bearer {settings.CLERK_SECRET_KEY}", "Content-Type": "application/json"},
                json={"email_address": email, "notify": True},
            )
        if clerk_response.status_code >= 400:
            await db.users.delete_one({"_id": inserted.inserted_id})
            if clerk_response.status_code in (400, 409, 422):
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Clerk could not invite this email. Check whether it already has an account or invitation.")
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The invitation service is temporarily unavailable")
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        await db.users.delete_one({"_id": inserted.inserted_id})
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The invitation service is temporarily unavailable") from exc

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db, action="INVITE_USER", entity="User", entity_id=str(inserted.inserted_id),
        user=current_user, details={"email": email, "role": data.role}, ip_address=ip_address,
    )
    created = await db.users.find_one({"_id": inserted.inserted_id}, {"password": 0})
    return {"success": True, "data": serialize_doc(created)}


@router.put("/users/{user_id}/role", status_code=status.HTTP_200_OK)
async def update_user_role(
    user_id: str,
    data: UpdateRoleSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_database)
):
    # Prevent self-promotion or self role modification
    if user_id == current_user["id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own role"
        )

    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    target_role = normalize_role(data.role)
    if target_role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role '{data.role}'. Must be one of: {', '.join(sorted(VALID_ROLES))}"
        )

    user_query = clinic_scope(current_user, {"_id": ObjectId(user_id)})
    previous = await db.users.find_one(user_query, {"password": 0})
    if not previous:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    updated = await db.users.find_one_and_update(
        user_query,
        {"$set": {"role": target_role, "updatedAt": datetime.now(timezone.utc)}},
        projection={"password": 0},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    metadata_synced = None
    if updated.get("clerkId"):
        try:
            await update_clerk_public_metadata(updated["clerkId"], {"role": target_role, "clinicId": str(updated.get("clinicId") or ""), "isActive": bool(updated.get("isActive", True))})
            await db.users.update_one({"_id": updated["_id"]}, {"$set": {"clerkMetadataSyncPending": False}})
            metadata_synced = True
        except HTTPException:
            await db.users.update_one({"_id": updated["_id"]}, {"$set": {"clerkMetadataSyncPending": True}})
            metadata_synced = False

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="UPDATE_USER_ROLE",
        entity="User",
        entity_id=user_id,
        user=current_user,
        details={"oldRole": previous.get("role"), "newRole": target_role},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(updated), "metadataSynced": metadata_synced}


@router.delete("/users/{user_id}", status_code=status.HTTP_200_OK)
async def delete_user(
    user_id: str,
    request: Request,
    current_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_database)
):
    if user_id == current_user["id"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete yourself")

    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Soft delete matching Express
    updated = await db.users.find_one_and_update(
        clinic_scope(current_user, {"_id": ObjectId(user_id)}),
        {"$set": {"isActive": False, "status": "deactivated", "updatedAt": datetime.now(timezone.utc)}},
        projection={"password": 0},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    metadata_synced = None
    if updated.get("clerkId"):
        try:
            await update_clerk_public_metadata(updated["clerkId"], {"role": updated.get("role", "patient"), "clinicId": str(updated.get("clinicId") or ""), "isActive": False})
            await db.users.update_one({"_id": updated["_id"]}, {"$set": {"clerkMetadataSyncPending": False}})
            metadata_synced = True
        except HTTPException:
            await db.users.update_one({"_id": updated["_id"]}, {"$set": {"clerkMetadataSyncPending": True}})
            metadata_synced = False

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="DELETE_USER",
        entity="User",
        entity_id=user_id,
        user=current_user,
        details={"deactivatedUserId": user_id},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(updated), "metadataSynced": metadata_synced}


@router.put("/users/{user_id}/status", status_code=status.HTTP_200_OK)
async def update_user_status(
    user_id: str,
    data: UserStatusSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_database)
):
    if user_id == current_user["id"] and not data.isActive:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own account")
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    updated = await db.users.find_one_and_update(
        clinic_scope(current_user, {"_id": ObjectId(user_id)}),
        {"$set": {"isActive": data.isActive, "status": "active" if data.isActive else "deactivated", "updatedAt": datetime.now(timezone.utc)}},
        projection={"password": 0}, return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    metadata_synced = None
    if updated.get("clerkId"):
        try:
            await update_clerk_public_metadata(updated["clerkId"], {"role": updated.get("role", "patient"), "clinicId": str(updated.get("clinicId") or ""), "isActive": data.isActive})
            await db.users.update_one({"_id": updated["_id"]}, {"$set": {"clerkMetadataSyncPending": False}})
            metadata_synced = True
        except HTTPException:
            await db.users.update_one({"_id": updated["_id"]}, {"$set": {"clerkMetadataSyncPending": True}})
            metadata_synced = False
    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db, action="ACTIVATE_USER" if data.isActive else "DEACTIVATE_USER", entity="User", entity_id=user_id,
        user=current_user, details={"isActive": data.isActive}, ip_address=ip_address,
    )
    return {"success": True, "data": serialize_doc(updated), "metadataSynced": metadata_synced}


@router.get("/user-stats", status_code=status.HTTP_200_OK)
@router.get("/stats", status_code=status.HTTP_200_OK, include_in_schema=False)
async def get_user_stats(
    current_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_database)
):
    pipeline = [
        {"$match": clinic_scope(current_user)},
        {"$group": {"_id": "$role", "count": {"$sum": 1}}}
    ]
    cursor = db.users.aggregate(pipeline)
    stats = await cursor.to_list(length=10)
    # Map into convenient key-value object
    stats_dict = {item["_id"]: item["count"] for item in stats if item.get("_id")}
    return {"success": True, "data": stats_dict}
