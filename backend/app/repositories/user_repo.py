from datetime import datetime, timezone
from typing import Optional, Dict, Any
import re

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase


async def get_user_by_clerk_id(db: AsyncDatabase, clerk_id: str) -> Optional[Dict[str, Any]]:
    if not clerk_id:
        return None
    return await db.users.find_one({"clerkId": clerk_id})


async def get_user_by_email(db: AsyncDatabase, email: str) -> Optional[Dict[str, Any]]:
    if not email:
        return None
    normalized = email.strip()
    return await db.users.find_one({"email": {"$regex": f"^{re.escape(normalized)}$", "$options": "i"}})


async def get_user_by_id(db: AsyncDatabase, user_id: str) -> Optional[Dict[str, Any]]:
    if not user_id or not ObjectId.is_valid(user_id):
        return None
    return await db.users.find_one({"_id": ObjectId(user_id)})


async def relink_deleted_clerk_identity(
    db: AsyncDatabase,
    user_id: ObjectId,
    previous_clerk_id: str,
    current_clerk_id: str,
) -> bool:
    """Atomically replace a confirmed deleted Clerk identity on one user row."""
    result = await db.users.update_one(
        {"_id": user_id, "clerkId": previous_clerk_id},
        {"$set": {"clerkId": current_clerk_id, "updatedAt": datetime.now(timezone.utc)}},
    )
    return bool(result.modified_count)


def _profile_fields(email: Optional[str], name: Optional[str], first_name: Optional[str], last_name: Optional[str], avatar: Optional[str], email_verified: Optional[bool]) -> Dict[str, Any]:
    clean_email = email.strip().lower() if email and email.strip() else None
    clean_first = (first_name or "").strip()
    clean_last = (last_name or "").strip()
    full_name = (name or f"{clean_first} {clean_last}").strip()
    if not full_name and clean_email:
        full_name = clean_email.split("@", 1)[0]
    if full_name:
        if not clean_first and not clean_last:
            name_parts = full_name.split(maxsplit=1)
            clean_first = name_parts[0]
            clean_last = name_parts[1] if len(name_parts) > 1 else ""
        fields: Dict[str, Any] = {
            "name": full_name,
            "fullName": full_name,
            "firstName": clean_first,
            "lastName": clean_last,
        }
    else:
        fields = {}
    if avatar:
        fields["avatar"] = avatar
        fields["avatarUrl"] = avatar
    if clean_email:
        fields["email"] = clean_email
    if email_verified is not None:
        fields["emailVerified"] = bool(email_verified)
    return fields


async def upsert_user_from_clerk(
    db: AsyncDatabase,
    clerk_id: str,
    email: Optional[str] = None,
    name: Optional[str] = None,
    avatar: Optional[str] = None,
    default_role: str = "patient",
    clinic_id: Optional[str] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    email_verified: Optional[bool] = None,
) -> Dict[str, Any]:
    """Idempotently provision/link a verified Clerk identity to its Mongo profile.

    MongoDB is authoritative for role, clinic, and active status. Client/Clerk
    metadata is never copied into those fields during sign-in.
    """
    if not clerk_id:
        raise HTTPException(status_code=401, detail="Your session could not be verified. Please sign in again.")
    if not clinic_id:
        raise HTTPException(status_code=503, detail="The clinic workspace is not configured yet.")

    now = datetime.now(timezone.utc)
    fields = _profile_fields(email, name, first_name, last_name, avatar, email_verified)
    existing = await get_user_by_clerk_id(db, clerk_id)

    if existing:
        updates = {**fields, "updatedAt": now}
        if not existing.get("clinicId"):
            updates["clinicId"] = clinic_id
        if "isActive" not in existing:
            updates["isActive"] = True
        if not existing.get("status"):
            updates["status"] = "active"
        try:
            return await db.users.find_one_and_update(
                {"_id": existing["_id"], "clerkId": clerk_id},
                {"$set": updates},
                projection={"password": 0},
                return_document=ReturnDocument.AFTER,
            ) or existing
        except DuplicateKeyError as exc:
            raise HTTPException(status_code=409, detail="This verified email is already linked to another DentCare account.") from exc

    clean_email = fields.get("email")
    if clean_email:
        existing_email = await get_user_by_email(db, clean_email)
        if existing_email:
            linked_clerk_id = existing_email.get("clerkId")
            if linked_clerk_id and linked_clerk_id != clerk_id:
                raise HTTPException(status_code=409, detail="This email is already linked to another DentCare account.")
            if email_verified is not True:
                raise HTTPException(status_code=403, detail="Verify this email address before linking your clinic account.")

            link_filter = {
                "_id": existing_email["_id"],
                "$or": [
                    {"clerkId": {"$exists": False}},
                    {"clerkId": None},
                    {"clerkId": ""},
                ],
            }
            link_updates = {**fields, "clerkId": clerk_id, "updatedAt": now}
            if not existing_email.get("clinicId"):
                link_updates["clinicId"] = clinic_id
            if "isActive" not in existing_email:
                link_updates["isActive"] = True
            if not existing_email.get("status"):
                link_updates["status"] = "active"
            try:
                linked = await db.users.find_one_and_update(
                    link_filter,
                    {"$set": link_updates},
                    projection={"password": 0},
                    return_document=ReturnDocument.AFTER,
                )
            except DuplicateKeyError as exc:
                raise HTTPException(status_code=409, detail="This email is already linked to another DentCare account.") from exc
            if linked:
                return linked
            linked = await get_user_by_clerk_id(db, clerk_id)
            if linked:
                return linked
            raise HTTPException(status_code=409, detail="This clinic account has already been linked to another sign-in.")

    new_user = {
        **fields,
        "clerkId": clerk_id,
        "name": fields.get("name") or "DentCare Patient",
        "fullName": fields.get("fullName") or "DentCare Patient",
        "firstName": fields.get("firstName") or "DentCare Patient",
        "lastName": fields.get("lastName") or "",
        "avatar": fields.get("avatar") or "default-avatar.png",
        "avatarUrl": fields.get("avatarUrl") or "default-avatar.png",
        "role": default_role,
        "clinicId": clinic_id,
        "phone": "",
        "specialization": "",
        "isActive": True,
        "status": "active",
        "loginCount": 0,
        "createdAt": now,
        "updatedAt": now,
    }
    try:
        created_or_existing = await db.users.find_one_and_update(
            {"clerkId": clerk_id},
            {"$setOnInsert": new_user},
            upsert=True,
            projection={"password": 0},
            return_document=ReturnDocument.AFTER,
        )
        if created_or_existing:
            return created_or_existing
    except DuplicateKeyError as exc:
        concurrent = await get_user_by_clerk_id(db, clerk_id)
        if concurrent:
            return concurrent
        if clean_email and await get_user_by_email(db, clean_email):
            raise HTTPException(status_code=409, detail="This email is already linked to another DentCare account.") from exc
        raise
    raise HTTPException(status_code=503, detail="DentCare could not save your clinic profile. Please retry.")
