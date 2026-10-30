from typing import Optional, Dict, Any
from bson import ObjectId
from fastapi import APIRouter, Depends, Request, status, HTTPException, Query
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import require_roles
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event
from datetime import datetime, timezone
from pydantic import BaseModel

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_roles("admin"))])


class UpdateRoleSchema(BaseModel):
    role: str


@router.get("/users", status_code=status.HTTP_200_OK)
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=0),
    db: AsyncDatabase = Depends(get_database)
):
    total = await db.users.count_documents({})
    skip = (page - 1) * limit if limit > 0 else 0
    cursor = db.users.find({}, {"password": 0}).sort("createdAt", -1)
    if limit > 0:
        cursor = cursor.skip(skip).limit(limit)

    users = await cursor.to_list(length=limit if limit > 0 else None)
    serialized = [serialize_doc(u) for u in users]
    return {
        "success": True,
        "count": len(serialized),
        "pagination": {
            "page": page,
            "limit": limit,
            "totalPages": (total + limit - 1) // limit if limit > 0 else 1,
            "total": total
        },
        "data": serialized
    }


@router.put("/users/{user_id}/role", status_code=status.HTTP_200_OK)
async def update_user_role(
    user_id: str,
    data: UpdateRoleSchema,
    request: Request,
    current_user: dict = Depends(require_roles("admin")),
    db: AsyncDatabase = Depends(get_database)
):
    if user_id == current_user["id"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot change your own role")

    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    updated = await db.users.find_one_and_update(
        {"_id": ObjectId(user_id)},
        {"$set": {"role": data.role, "updatedAt": datetime.now(timezone.utc)}},
        projection={"password": 0},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="UPDATE_USER_ROLE",
        entity="User",
        entity_id=user_id,
        user=current_user,
        details={"newRole": data.role},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(updated)}


@router.delete("/users/{user_id}", status_code=status.HTTP_200_OK)
async def delete_user(
    user_id: str,
    request: Request,
    current_user: dict = Depends(require_roles("admin")),
    db: AsyncDatabase = Depends(get_database)
):
    if user_id == current_user["id"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete yourself")

    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Soft delete matching Express
    updated = await db.users.find_one_and_update(
        {"_id": ObjectId(user_id)},
        {"$set": {"isActive": False, "updatedAt": datetime.now(timezone.utc)}},
        projection={"password": 0},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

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

    return {"success": True, "data": serialize_doc(updated)}


@router.get("/user-stats", status_code=status.HTTP_200_OK)
@router.get("/stats", status_code=status.HTTP_200_OK, include_in_schema=False)
async def get_user_stats(
    db: AsyncDatabase = Depends(get_database)
):
    pipeline = [
        {"$group": {"_id": "$role", "count": {"$sum": 1}}}
    ]
    cursor = db.users.aggregate(pipeline)
    stats = await cursor.to_list(length=10)
    return {"success": True, "data": stats}
