from typing import Optional, Dict, Any
from bson import ObjectId
from fastapi import APIRouter, Depends, Request, status, HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import require_roles
from app.core.security import get_password_hash
from app.schemas.user import UserAdminCreateSchema, UserAdminUpdateSchema
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event
from datetime import datetime, timezone

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_roles("admin"))])


@router.get("/users", status_code=status.HTTP_200_OK)
async def list_users(
    db: AsyncDatabase = Depends(get_database)
):
    users = await db.users.find({}, {"password": 0}).sort("createdAt", -1).to_list(length=100)
    serialized = [serialize_doc(u) for u in users]
    return {"success": True, "count": len(serialized), "data": serialized}


@router.post("/users", status_code=status.HTTP_201_CREATED)
async def create_user(
    data: UserAdminCreateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("admin")),
    db: AsyncDatabase = Depends(get_database)
):
    existing = await db.users.find_one({"email": data.email.lower()})
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already registered")

    now = datetime.now(timezone.utc)
    clinic_obj_id = ObjectId(data.clinicId) if data.clinicId and ObjectId.is_valid(data.clinicId) else None

    user_doc = {
        "name": data.name,
        "email": data.email.lower(),
        "password": get_password_hash(data.password),
        "role": data.role,
        "phone": data.phone or "",
        "specialization": data.specialization or "",
        "avatar": "default-avatar.png",
        "clinicId": clinic_obj_id,
        "isActive": data.isActive,
        "createdAt": now,
        "updatedAt": now
    }

    res = await db.users.insert_one(user_doc)
    user_doc["_id"] = res.inserted_id
    del user_doc["password"]

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="CREATE",
        entity="User",
        entity_id=str(res.inserted_id),
        user=current_user,
        details={"email": data.email, "role": data.role},
        ip_address=ip_address
    )

    return {"success": True, "data": serialize_doc(user_doc)}


@router.put("/users/{user_id}", status_code=status.HTTP_200_OK)
async def update_user(
    user_id: str,
    data: UserAdminUpdateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("admin")),
    db: AsyncDatabase = Depends(get_database)
):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    update_fields = data.model_dump(exclude_unset=True)
    if "email" in update_fields and update_fields["email"]:
        existing = await db.users.find_one({"email": update_fields["email"].lower(), "_id": {"$ne": ObjectId(user_id)}})
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already taken")
        update_fields["email"] = update_fields["email"].lower()

    if "clinicId" in update_fields and update_fields["clinicId"]:
        if ObjectId.is_valid(update_fields["clinicId"]):
            update_fields["clinicId"] = ObjectId(update_fields["clinicId"])
        else:
            del update_fields["clinicId"]

    update_fields["updatedAt"] = datetime.now(timezone.utc)

    updated = await db.users.find_one_and_update(
        {"_id": ObjectId(user_id)},
        {"$set": update_fields},
        projection={"password": 0},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="ROLE_CHANGE" if "role" in update_fields else "UPDATE",
        entity="User",
        entity_id=user_id,
        user=current_user,
        details={"updatedFields": list(update_fields.keys())},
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
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user_id == current_user["id"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete your own account")

    res = await db.users.delete_one({"_id": ObjectId(user_id)})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    ip_address = request.client.host if request.client else None
    await log_audit_event(
        db=db,
        action="DELETE",
        entity="User",
        entity_id=user_id,
        user=current_user,
        details={"deletedUserId": user_id},
        ip_address=ip_address
    )

    return {"success": True, "data": {}}


@router.get("/audit-logs", status_code=status.HTTP_200_OK)
async def get_audit_logs(
    db: AsyncDatabase = Depends(get_database)
):
    logs = await db.audit_logs.find().sort("timestamp", -1).limit(100).to_list(length=100)
    serialized = [serialize_doc(l) for l in logs]
    return {"success": True, "count": len(serialized), "data": serialized}


@router.get("/stats", status_code=status.HTTP_200_OK)
async def get_admin_stats(
    db: AsyncDatabase = Depends(get_database)
):
    total_users = await db.users.count_documents({})
    total_patients = await db.patients.count_documents({})
    total_appointments = await db.appointments.count_documents({})
    total_treatments = await db.treatments.count_documents({})
    recent_logs = await db.audit_logs.find().sort("timestamp", -1).limit(10).to_list(length=10)

    return {
        "success": True,
        "data": {
            "totalUsers": total_users,
            "totalPatients": total_patients,
            "totalAppointments": total_appointments,
            "totalTreatments": total_treatments,
            "recentAuditLogs": [serialize_doc(l) for l in recent_logs]
        }
    }
