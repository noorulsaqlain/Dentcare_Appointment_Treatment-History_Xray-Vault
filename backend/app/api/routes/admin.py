from typing import Optional, Dict, Any, Literal
import re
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
from app.core.clerk import update_clerk_public_metadata

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_roles("administrator"))])

VALID_ROLES = {"administrator", "dentist", "patient"}


class UpdateRoleSchema(BaseModel):
    role: str = Field(..., description="Target role: administrator, dentist, or patient")


class InviteUserSchema(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    role: Literal["administrator", "dentist"]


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
    filter_parts: list[Dict[str, Any]] = [clinic_scope(current_user), {"role": {"$in": ["administrator", "admin", "dentist", "patient"]}}]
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


@router.post("/users/invitations", status_code=status.HTTP_410_GONE)
async def invite_user(
    data: InviteUserSchema,
    current_user: dict = Depends(require_roles("administrator")),
):
    raise HTTPException(status_code=status.HTTP_410_GONE, detail="Staff accounts are managed through backend environment configuration")


@router.put("/users/{user_id}/role", status_code=status.HTTP_410_GONE)
async def update_user_role(
    user_id: str,
    data: UpdateRoleSchema,
    current_user: dict = Depends(require_roles("administrator")),
):
    raise HTTPException(status_code=status.HTTP_410_GONE, detail="Account roles are managed through clinic configuration")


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
        clinic_scope(current_user, {"_id": ObjectId(user_id), "role": {"$in": ["administrator", "admin", "dentist", "patient"]}}),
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
        clinic_scope(current_user, {"_id": ObjectId(user_id), "role": {"$in": ["administrator", "admin", "dentist", "patient"]}}),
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
        {"$match": {"$and": [clinic_scope(current_user), {"role": {"$in": ["administrator", "admin", "dentist", "patient"]}}]}},
        {"$group": {"_id": "$role", "count": {"$sum": 1}}}
    ]
    cursor = await db.users.aggregate(pipeline)
    stats = await cursor.to_list(length=10)
    # Map into convenient key-value object
    stats_dict = {item["_id"]: item["count"] for item in stats if item.get("_id")}
    return {"success": True, "data": stats_dict}
