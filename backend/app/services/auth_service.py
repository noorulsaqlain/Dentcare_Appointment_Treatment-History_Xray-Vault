from datetime import datetime, timezone
from typing import Dict, Any, Optional
import logging
import re

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.clerk import clerk_user_exists, fetch_clerk_user_profile
from app.core.clerk import update_clerk_public_metadata
from app.core.config import settings
from app.database.connection import ensure_default_clinic
from app.repositories import user_repo
from app.schemas.base import serialize_doc
from app.schemas.user import UpdateDetailsSchema
from app.services.audit_service import log_audit_event
from app.services.patient_service import generate_patient_id

logger = logging.getLogger("dentcare.auth_service")


def _email_verification_claim(payload: Dict[str, Any]) -> Optional[bool]:
    value = payload.get("email_verified", payload.get("emailVerified"))
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "verified", "1"}


async def sync_clerk_user(
    db: AsyncDatabase,
    clerk_id: str,
    clerk_payload: Optional[Dict[str, Any]] = None,
    client_ip: Optional[str] = None,
    user_agent: Optional[str] = None,
    provided_email: Optional[str] = None,
    provided_name: Optional[str] = None,
    provided_avatar: Optional[str] = None,
    force_profile_update: bool = False,
) -> Dict[str, Any]:
    """Get or create the Mongo application identity for a verified Clerk subject."""
    payload = clerk_payload or {}
    user = await user_repo.get_user_by_clerk_id(db, clerk_id)
    if user:
        if not force_profile_update and (not user.get("isActive", True) or user.get("status") in {"suspended", "deactivated"}):
            raise HTTPException(status_code=403, detail="This DentCare account is inactive. Contact your clinic administrator.")
        if not force_profile_update and user.get("clinicId") and user.get("status"):
            return user
        clinic_id = user.get("clinicId")
        if not clinic_id:
            clinic = await ensure_default_clinic(db)
            clinic_id = str(clinic["_id"])
        updated_user = await user_repo.upsert_user_from_clerk(
            db=db,
            clerk_id=clerk_id,
            email=payload.get("email") or payload.get("email_address"),
            name=payload.get("name") or payload.get("full_name"),
            avatar=payload.get("picture") or payload.get("avatar_url"),
            default_role="patient",
            clinic_id=str(clinic_id),
            first_name=payload.get("first_name") or payload.get("given_name"),
            last_name=payload.get("last_name") or payload.get("family_name"),
            email_verified=_email_verification_claim(payload),
        )
        if updated_user.get("role") == "patient" and updated_user.get("isActive", True):
            await ensure_patient_record(db, updated_user)
        return updated_user

    clinic = await ensure_default_clinic(db)
    clinic_id = str(clinic["_id"])

    email = provided_email or payload.get("email") or payload.get("email_address")
    name = provided_name or payload.get("name") or payload.get("full_name")
    first_name = payload.get("first_name") or payload.get("given_name")
    last_name = payload.get("last_name") or payload.get("family_name")
    avatar = provided_avatar or payload.get("picture") or payload.get("avatar_url") or payload.get("avatar")
    email_verified = _email_verification_claim(payload)

    existing_email = await user_repo.get_user_by_email(db, email) if email else None
    # Email linking is how an Admin invitation becomes a Clerk account. Confirm
    # ownership with Clerk before linking a pre-provisioned staff record.
    if not email or not name or (existing_email and email_verified is not True):
        clerk_profile = await fetch_clerk_user_profile(clerk_id)
        if clerk_profile:
            email = clerk_profile.get("email") or email
            name = clerk_profile.get("name") or name
            first_name = clerk_profile.get("firstName") or first_name
            last_name = clerk_profile.get("lastName") or last_name
            avatar = clerk_profile.get("avatar") or avatar
            if clerk_profile.get("emailVerified") is not None:
                email_verified = bool(clerk_profile["emailVerified"])
            existing_email = await user_repo.get_user_by_email(db, email) if email else None

    if not email and not existing_email:
        raise HTTPException(
            status_code=503,
            detail="DentCare could not retrieve your email from Clerk. Please retry sign-in or contact support.",
        )

    # Clerk may issue a new subject after an account was deleted/recreated or
    # when a project moves between Clerk instances. Recover that existing
    # DentCare profile only when this login proves ownership of the email and
    # the old subject is confirmed absent from the configured Clerk instance.
    # An active or inconclusive old identity is never replaced automatically.
    if existing_email:
        previous_clerk_id = str(existing_email.get("clerkId") or "").strip()
        if previous_clerk_id and previous_clerk_id != clerk_id:
            if email_verified is not True:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This email is linked to another sign-in. Verify the email or contact the clinic administrator.",
                )
            if await clerk_user_exists(previous_clerk_id):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This email is linked to an existing DentCare sign-in. Contact the clinic administrator to recover access.",
                )
            relinked = await user_repo.relink_deleted_clerk_identity(
                db,
                existing_email["_id"],
                previous_clerk_id,
                clerk_id,
            )
            if not relinked:
                concurrent = await user_repo.get_user_by_clerk_id(db, clerk_id)
                if concurrent:
                    return concurrent
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This email changed during sign-in. Please retry.",
                )
            existing_email = await user_repo.get_user_by_clerk_id(db, clerk_id)

    user = await user_repo.upsert_user_from_clerk(
        db=db,
        clerk_id=clerk_id,
        email=email,
        name=name,
        avatar=avatar,
        default_role="patient",
        clinic_id=clinic_id,
        first_name=first_name,
        last_name=last_name,
        email_verified=email_verified,
    )

    if existing_email and user.get("role") != "patient":
        try:
            await update_clerk_public_metadata(
                clerk_id,
                {"role": user.get("role"), "clinicId": str(user.get("clinicId") or clinic_id), "isActive": bool(user.get("isActive", True))},
            )
            await db.users.update_one({"_id": user["_id"]}, {"$set": {"clerkMetadataSyncPending": False}})
        except HTTPException:
            await db.users.update_one({"_id": user["_id"]}, {"$set": {"clerkMetadataSyncPending": True}})
            logger.warning("clerk_role_metadata_sync_pending user_id=%s source=admin_invitation", str(user.get("_id")))

    if user.get("role", "patient") == "patient":
        await ensure_patient_record(db, user)

    action = "USER_LINKED" if existing_email else "USER_CREATED"
    await log_audit_event(
        db=db,
        action=action,
        entity="User",
        entity_id=str(user.get("_id", "")),
        user=user,
        details={"source": "clerk_first_sign_in"},
        ip_address=client_ip,
        user_agent=user_agent,
    )
    return user


async def correct_clerk_role_metadata(
    db: AsyncDatabase,
    user: Dict[str, Any],
    clerk_metadata: Dict[str, Any],
    request_id: str = "unknown",
) -> None:
    """Treat MongoDB as authoritative and repair stale Clerk public role metadata."""
    metadata_role = str(clerk_metadata.get("role") or "").strip().lower()
    actual_role = str(user.get("role") or "patient").strip().lower()
    if metadata_role == "admin":
        metadata_role = "administrator"
    if actual_role == "admin":
        actual_role = "administrator"
    if not metadata_role or metadata_role == actual_role or not user.get("clerkId"):
        return
    logger.warning(
        "clerk_role_metadata_corrected request_id=%s user_id=%s source=mongodb",
        request_id,
        str(user.get("_id") or user.get("id") or "unknown"),
    )
    await update_clerk_public_metadata(
        user["clerkId"],
        {"role": actual_role, "clinicId": str(user.get("clinicId") or ""), "isActive": bool(user.get("isActive", True))},
    )
    await db.users.update_one({"_id": user.get("_id")}, {"$set": {"clerkMetadataSyncPending": False}})
    await log_audit_event(
        db=db,
        action="CORRECT_CLERK_ROLE_METADATA",
        entity="User",
        entity_id=str(user.get("_id") or user.get("id") or ""),
        user=user,
        details={"source": "mongodb_authoritative"},
    )


async def ensure_patient_record(db: AsyncDatabase, user: Dict[str, Any]) -> Dict[str, Any]:
    """Create or attach exactly one patient record to a patient login."""
    if user.get("role") != "patient":
        return {}
    user_id = user.get("_id")
    if not isinstance(user_id, ObjectId):
        if not ObjectId.is_valid(str(user_id or "")):
            raise HTTPException(status_code=503, detail="DentCare could not link your patient profile. Please retry.")
        user_id = ObjectId(str(user_id))

    clinic_id = user.get("clinicId") or settings.DEFAULT_CLINIC_ID
    clinic_values = [clinic_id]
    if ObjectId.is_valid(str(clinic_id)):
        clinic_values.append(ObjectId(str(clinic_id)))
    clinic_filter = {"clinicId": {"$in": clinic_values}}
    clerk_user_id = str(user.get("clerkId") or "").strip()
    if clerk_user_id:
        linked_by_clerk_id = await db.patients.find_one({**clinic_filter, "clerkUserId": clerk_user_id})
        if linked_by_clerk_id:
            await _store_patient_link(db, user_id, linked_by_clerk_id)
            return linked_by_clerk_id
    linked = await db.patients.find_one({**clinic_filter, "userId": user_id})
    if not linked:
        linked = await db.patients.find_one({**clinic_filter, "userId": str(user_id)})
    if linked:
        existing_clerk_id = str(linked.get("clerkUserId") or "").strip()
        if clerk_user_id and existing_clerk_id and existing_clerk_id != clerk_user_id:
            user_email = str(user.get("email") or "").strip().lower()
            patient_email = str(linked.get("email") or "").strip().lower()
            if not user.get("emailVerified") or not user_email or patient_email != user_email:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Patient record is linked to another sign-in identity")
            repaired_link = await db.patients.update_one(
                {
                    "_id": linked["_id"],
                    "clerkUserId": existing_clerk_id,
                    "$or": [{"userId": user_id}, {"userId": str(user_id)}],
                },
                {"$set": {"clerkUserId": clerk_user_id, "updatedAt": datetime.now(timezone.utc)}},
            )
            if not repaired_link.modified_count:
                refreshed = await db.patients.find_one({"_id": linked["_id"], "clerkUserId": clerk_user_id})
                if not refreshed:
                    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Patient record is linked to another sign-in identity")
                linked = refreshed
            else:
                linked["clerkUserId"] = clerk_user_id
        if clerk_user_id and existing_clerk_id != clerk_user_id:
            if not existing_clerk_id:
                await db.patients.update_one(
                    {"_id": linked["_id"], "$or": [{"clerkUserId": {"$exists": False}}, {"clerkUserId": None}, {"clerkUserId": ""}]},
                    {"$set": {"clerkUserId": clerk_user_id, "updatedAt": datetime.now(timezone.utc)}},
                )
                linked["clerkUserId"] = clerk_user_id
        await _store_patient_link(db, user_id, linked)
        return linked

    email = str(user.get("email") or "").strip().lower()
    if email:
        match = await db.patients.find_one({
            **clinic_filter,
            "email": {"$regex": f"^{re.escape(email)}$", "$options": "i"},
            "$and": [
                {"$or": [{"userId": {"$exists": False}}, {"userId": None}, {"userId": str(user_id)}, {"userId": user_id}]},
                {"$or": [{"clerkUserId": {"$exists": False}}, {"clerkUserId": None}, {"clerkUserId": ""}, {"clerkUserId": clerk_user_id}]},
            ],
        })
        if match:
            attached = await db.patients.find_one_and_update(
                {
                    "_id": match["_id"],
                    "$and": [
                        {"$or": [{"userId": {"$exists": False}}, {"userId": None}, {"userId": str(user_id)}, {"userId": user_id}]},
                        {"$or": [{"clerkUserId": {"$exists": False}}, {"clerkUserId": None}, {"clerkUserId": ""}, {"clerkUserId": clerk_user_id}]},
                    ],
                },
                {"$set": {"userId": user_id, **({"clerkUserId": clerk_user_id} if clerk_user_id else {}), "updatedAt": datetime.now(timezone.utc)}},
                return_document=ReturnDocument.AFTER,
            )
            if attached:
                await _store_patient_link(db, user_id, attached)
                return attached

    name = str(user.get("fullName") or user.get("name") or "DentCare Patient").strip()
    parts = name.split(maxsplit=1)
    now = datetime.now(timezone.utc)
    patient_number = await generate_patient_id(db, str(clinic_id))
    patient = {
        "userId": user_id,
        **({"clerkUserId": clerk_user_id} if clerk_user_id else {}),
        "clinicId": clinic_id,
        "patientNumber": patient_number,
        "patientId": patient_number,
        "name": name,
        "fullName": name,
        "firstName": user.get("firstName") or parts[0],
        "lastName": user.get("lastName") or (parts[1] if len(parts) > 1 else ""),
        "email": email,
        "phone": user.get("phone") or "",
        "dateOfBirth": None,
        "gender": None,
        "address": {},
        "emergencyContact": {},
        "medicalHistory": "",
        "allergies": [],
        "medications": [],
        "chronicConditions": [],
        "bloodGroup": "",
        "status": "active",
        "createdAt": now,
        "updatedAt": now,
    }
    try:
        result = await db.patients.find_one_and_update(
            {"userId": user_id},
            {"$setOnInsert": patient},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
    except DuplicateKeyError:
        # Another simultaneous workspace request won the unique userId index.
        result = await db.patients.find_one({**clinic_filter, "userId": user_id})
        if not result:
            raise
    if not result:
        raise HTTPException(status_code=503, detail="DentCare could not create your patient profile. Please retry.")
    await _store_patient_link(db, user_id, result)
    return result


async def _store_patient_link(db: AsyncDatabase, user_id: ObjectId, patient: Dict[str, Any]) -> None:
    await db.users.update_one(
        {"_id": user_id},
        {"$set": {"patientId": patient["_id"], "updatedAt": datetime.now(timezone.utc)}},
    )


async def record_login(
    db: AsyncDatabase,
    user: Dict[str, Any],
    client_ip: Optional[str],
    user_agent: Optional[str],
    selected_role: Optional[str] = None,
) -> Dict[str, Any]:
    """Update login counters and write login/role-hint audit entries."""
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="DentCare clinic database is currently unavailable. Please retry in a few moments."
        )
    user_id = user.get("_id") or user.get("id")
    if not isinstance(user_id, ObjectId):
        user_id = ObjectId(str(user_id)) if ObjectId.is_valid(str(user_id or "")) else None
    if user_id is None:
        raise HTTPException(status_code=503, detail="DentCare could not load your clinic profile. Please retry.")
    now = datetime.now(timezone.utc)
    updated = await db.users.find_one_and_update(
        {"_id": user_id},
        {"$set": {"lastLoginAt": now, "updatedAt": now}, "$inc": {"loginCount": 1}},
        projection={"password": 0},
        return_document=ReturnDocument.AFTER,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Your DentCare profile could not be found.")
    if updated.get("role") == "patient":
        patient = await ensure_patient_record(db, updated)
        updated["patientId"] = patient.get("_id")

    await log_audit_event(
        db=db,
        action="LOGIN_SUCCESS",
        entity="User",
        entity_id=str(user_id),
        user=updated,
        details={"source": "workspace"},
        ip_address=client_ip,
        user_agent=user_agent,
    )
    normalized_selected = "administrator" if selected_role == "admin" else selected_role
    normalized_actual = "administrator" if updated.get("role") == "admin" else updated.get("role")
    if normalized_selected and normalized_selected != normalized_actual:
        await log_audit_event(
            db=db,
            action="ROLE_MISMATCH",
            entity="User",
            entity_id=str(user_id),
            user=updated,
            details={"selectedRole": normalized_selected, "assignedRole": normalized_actual},
            ip_address=client_ip,
            user_agent=user_agent,
        )
    return updated


async def record_logout(db: AsyncDatabase, user: Dict[str, Any], client_ip: Optional[str], user_agent: Optional[str]) -> None:
    await log_audit_event(
        db=db,
        action="LOGOUT",
        entity="User",
        entity_id=str(user.get("id") or user.get("_id") or ""),
        user=user,
        details={"source": "client_sign_out"},
        ip_address=client_ip,
        user_agent=user_agent,
    )


async def get_user_profile(db: AsyncDatabase, user_id: str) -> Dict[str, Any]:
    user = await user_repo.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Your DentCare profile could not be found.")
    return {"success": True, "data": serialize_doc(user)}


async def update_user_details(db: AsyncDatabase, user_id: str, data: UpdateDetailsSchema) -> Dict[str, Any]:
    update_fields: Dict[str, Any] = {"updatedAt": datetime.now(timezone.utc)}
    if data.name is not None:
        update_fields["name"] = data.name
        update_fields["fullName"] = data.name
    if data.phone is not None:
        update_fields["phone"] = data.phone
    if data.specialization is not None:
        update_fields["specialization"] = data.specialization

    updated = await db.users.find_one_and_update(
        {"_id": ObjectId(user_id)},
        {"$set": update_fields},
        projection={"password": 0},
        return_document=ReturnDocument.AFTER,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return {"success": True, "data": serialize_doc(updated)}
