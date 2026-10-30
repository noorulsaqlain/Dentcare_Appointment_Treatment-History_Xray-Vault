from datetime import datetime, timezone
from typing import Dict, Any, Tuple
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase
from app.core.security import verify_password, get_password_hash, create_access_token
from app.schemas.user import UserRegisterSchema, UserLoginSchema, UpdateDetailsSchema, UpdatePasswordSchema
from app.schemas.base import serialize_doc
from app.services.audit_service import log_audit_event


def format_auth_response(user_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Formats auth response matching exact Node contract."""
    user_id = str(user_doc["_id"])
    role = user_doc.get("role", "receptionist")
    clinic_id = str(user_doc.get("clinicId")) if user_doc.get("clinicId") else None
    token = create_access_token(user_id=user_id, role=role, clinic_id=clinic_id)
    return {
        "success": True,
        "token": token,
        "user": {
            "id": user_id,
            "name": user_doc["name"],
            "email": user_doc["email"],
            "role": role,
            "avatar": user_doc.get("avatar", "default-avatar.png")
        }
    }


async def register_user(
    db: AsyncDatabase,
    data: UserRegisterSchema,
    ip_address: str = None,
    user_agent: str = None
) -> Dict[str, Any]:
    """Registers a new user and generates a JWT token."""
    existing = await db.users.find_one({"email": data.email.lower()})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{data.email}' is already registered"
        )

    clinic_obj_id = ObjectId(data.clinicId) if data.clinicId and ObjectId.is_valid(data.clinicId) else None
    now = datetime.now(timezone.utc)
    user_doc = {
        "name": data.name,
        "email": data.email.lower(),
        "password": get_password_hash(data.password),
        "role": data.role,
        "phone": data.phone or "",
        "specialization": data.specialization or "",
        "avatar": "default-avatar.png",
        "clinicId": clinic_obj_id,
        "isActive": True,
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.users.insert_one(user_doc)
    user_doc["_id"] = result.inserted_id

    await log_audit_event(
        db=db,
        action="CREATE",
        entity="User",
        entity_id=str(result.inserted_id),
        user={"id": str(result.inserted_id), "name": data.name, "role": data.role, "clinicId": data.clinicId},
        details={"email": data.email, "role": data.role},
        ip_address=ip_address,
        user_agent=user_agent
    )

    return format_auth_response(user_doc)


async def login_user(
    db: AsyncDatabase,
    data: UserLoginSchema,
    ip_address: str = None,
    user_agent: str = None
) -> Dict[str, Any]:
    """Validates credentials and logs in the user."""
    user = await db.users.find_one({"email": data.email.lower()})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    if not verify_password(data.password, user.get("password", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    if not user.get("isActive", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is deactivated"
        )

    # Log successful login
    await log_audit_event(
        db=db,
        action="LOGIN",
        entity="User",
        entity_id=str(user["_id"]),
        user={"id": str(user["_id"]), "name": user["name"], "role": user["role"], "clinicId": str(user.get("clinicId", ""))},
        details={"email": data.email},
        ip_address=ip_address,
        user_agent=user_agent
    )

    return format_auth_response(user)


async def get_user_profile(db: AsyncDatabase, user_id: str) -> Dict[str, Any]:
    """Retrieves authenticated user profile excluding password."""
    user = await db.users.find_one({"_id": ObjectId(user_id)}, {"password": 0})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return {"success": True, "data": serialize_doc(user)}


async def update_user_details(
    db: AsyncDatabase,
    user_id: str,
    data: UpdateDetailsSchema
) -> Dict[str, Any]:
    """Updates user personal details."""
    update_fields: Dict[str, Any] = {"updatedAt": datetime.now(timezone.utc)}
    if data.name is not None:
        update_fields["name"] = data.name
    if data.email is not None:
        existing = await db.users.find_one({"email": data.email.lower(), "_id": {"$ne": ObjectId(user_id)}})
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already taken")
        update_fields["email"] = data.email.lower()
    if data.phone is not None:
        update_fields["phone"] = data.phone
    if data.specialization is not None:
        update_fields["specialization"] = data.specialization

    updated = await db.users.find_one_and_update(
        {"_id": ObjectId(user_id)},
        {"$set": update_fields},
        projection={"password": 0},
        return_document=True
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return {"success": True, "data": serialize_doc(updated)}


async def update_user_password(
    db: AsyncDatabase,
    user_id: str,
    data: UpdatePasswordSchema
) -> Dict[str, Any]:
    """Validates current password and updates to new password."""
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if not verify_password(data.currentPassword, user.get("password", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password is incorrect")

    new_hash = get_password_hash(data.newPassword)
    await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"password": new_hash, "updatedAt": datetime.now(timezone.utc)}}
    )

    return format_auth_response(user)
