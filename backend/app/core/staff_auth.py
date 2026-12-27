"""Environment-managed staff authentication helpers."""

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import hashlib
import threading
import time
from typing import Any, Dict, Optional
import secrets

import bcrypt
import jwt
from bson import ObjectId
from fastapi import HTTPException
from jwt import PyJWTError
from pydantic import EmailStr, TypeAdapter, ValidationError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import settings
from app.database.connection import ensure_default_clinic

STAFF_ROLES = {"administrator", "dentist", "receptionist"}
STAFF_COOKIE_NAME = "dentcare_staff_session"
_attempts: dict[str, deque[float]] = defaultdict(deque)
_attempts_lock = threading.Lock()
_dummy_password_hash = bcrypt.hashpw(secrets.token_bytes(32), bcrypt.gensalt(rounds=12))
_email_adapter = TypeAdapter(EmailStr)


def reset_login_attempts() -> None:
    """Test helper to reset process-local login throttling."""
    with _attempts_lock:
        _attempts.clear()


def check_login_rate_limit(ip_address: str, now: Optional[float] = None) -> None:
    timestamp = now if now is not None else time.monotonic()
    with _attempts_lock:
        attempts = _attempts[ip_address]
        while attempts and timestamp - attempts[0] >= 60:
            attempts.popleft()
        if len(attempts) >= 5:
            raise HTTPException(status_code=429, detail="Too many sign-in attempts. Wait a minute and try again.")
        attempts.append(timestamp)


def _password_bytes(password: str) -> bytes:
    return hashlib.sha256(password.encode("utf-8")).digest()


def hash_staff_password(password: str) -> bytes:
    return bcrypt.hashpw(_password_bytes(password), bcrypt.gensalt(rounds=12))


def verify_staff_password(password: str, encoded_hash: Optional[str | bytes]) -> bool:
    candidate = encoded_hash.encode("utf-8") if isinstance(encoded_hash, str) else encoded_hash
    if not candidate:
        candidate = _dummy_password_hash
    try:
        return bcrypt.checkpw(_password_bytes(password), candidate)
    except (ValueError, TypeError):
        bcrypt.checkpw(_password_bytes(password), _dummy_password_hash)
        return False


def create_staff_access_token(user_id: str, role: str) -> str:
    if len(settings.STAFF_JWT_SECRET) < 32:
        raise RuntimeError("Staff authentication is not configured")
    if role not in STAFF_ROLES or not ObjectId.is_valid(user_id):
        raise ValueError("Invalid staff identity")
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": user_id, "role": role, "typ": "staff", "iat": now, "exp": now + timedelta(hours=1)},
        settings.STAFF_JWT_SECRET,
        algorithm="HS256",
    )


def verify_staff_access_token(token: str) -> Dict[str, Any]:
    if len(settings.STAFF_JWT_SECRET) < 32:
        raise HTTPException(status_code=503, detail="Staff sign-in is not configured")
    try:
        payload = jwt.decode(
            token,
            settings.STAFF_JWT_SECRET,
            algorithms=["HS256"],
            options={"require": ["sub", "role", "typ", "iat", "exp"]},
        )
        if payload.get("typ") != "staff" or payload.get("role") not in STAFF_ROLES or not ObjectId.is_valid(payload.get("sub", "")):
            raise PyJWTError("Invalid staff claims")
        return payload
    except PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Your session is invalid or expired. Please sign in again.") from exc


def staff_cookie_options() -> Dict[str, Any]:
    production = str(settings.ENVIRONMENT).lower() in {"production", "preview"}
    return {
        "key": STAFF_COOKIE_NAME,
        "httponly": True,
        "secure": production,
        "samesite": "none" if production else "lax",
        "path": "/api",
        "max_age": 3600,
    }


def staff_accounts_from_settings() -> list[dict[str, Any]]:
    accounts = [
        {"role": "administrator", "email": settings.STAFF_ADMIN_EMAIL, "name": settings.STAFF_ADMIN_NAME, "password": settings.STAFF_ADMIN_PASSWORD},
        {"role": "receptionist", "email": settings.STAFF_RECEPTION_EMAIL, "name": settings.STAFF_RECEPTION_NAME, "password": settings.STAFF_RECEPTION_PASSWORD},
        {
            "role": "dentist", "email": settings.STAFF_DOCTOR_EMAIL, "name": settings.STAFF_DOCTOR_NAME,
            "password": settings.STAFF_DOCTOR_PASSWORD, "degree": settings.STAFF_DOCTOR_DEGREE or "BDS",
            "specialization": settings.STAFF_DOCTOR_SPECIALIZATION or "FCPS (Orthodontics)",
            "experienceYears": settings.STAFF_DOCTOR_EXPERIENCE_YEARS,
            "consultationFeePKR": settings.STAFF_DOCTOR_CONSULTATION_FEE_PKR,
            "weeklyTimings": settings.STAFF_DOCTOR_WEEKLY_TIMINGS or "Monday-Saturday, 10:00-18:00",
            "bio": settings.STAFF_DOCTOR_BIO or "Dr. Ayesha Khan provides orthodontic care focused on comfortable, clear treatment plans.",
            "avatar": settings.STAFF_DOCTOR_PHOTO or "/images/login-doctor.webp",
        },
    ]
    if len(settings.STAFF_JWT_SECRET) < 32:
        raise RuntimeError("Set STAFF_JWT_SECRET to a random value of at least 32 characters")
    for account in accounts:
        account["email"] = str(account["email"] or "").strip().lower()
        account["name"] = str(account["name"] or "").strip()
        try:
            account["email"] = str(_email_adapter.validate_python(account["email"])).lower()
        except ValidationError as exc:
            raise RuntimeError("Set each staff email to a valid email address in backend/.env") from exc
        password = account["password"] or ""
        if (
            not account["name"]
            or len(password) < 16
            or not any(char.isupper() for char in password)
            or not any(char.islower() for char in password)
            or not any(char.isdigit() for char in password)
            or not any(not char.isalnum() for char in password)
        ):
            raise RuntimeError("Set each staff name and a mixed-character password of at least 16 characters in backend/.env")
    if len({account["email"] for account in accounts}) != 3:
        raise RuntimeError("Each staff role must use a distinct email address")
    return accounts


async def seed_staff_accounts(db: AsyncDatabase) -> None:
    """Idempotently create or update the three fixed staff identities."""
    accounts = staff_accounts_from_settings()
    clinic = await ensure_default_clinic(db)
    clinic_id = str(clinic["_id"])
    now = datetime.now(timezone.utc)

    for account in accounts:
        role = account["role"]
        staff_record = await db.users_staff.find_one({"role": role})
        existing_profile = await db.users.find_one({"email": account["email"]})
        role_profile = await db.users.find_one({"role": {"$in": [role, "admin"]} if role == "administrator" else role})
        if existing_profile and existing_profile.get("role") not in {role, "admin" if role == "administrator" else role}:
            raise RuntimeError("A configured staff email is already assigned to a different DentCare role")
        user_id = staff_record.get("_id") if staff_record else (
            existing_profile.get("_id") if existing_profile else (role_profile.get("_id") if role_profile else ObjectId())
        )
        existing_user_id = await db.users.find_one({"_id": user_id})
        if existing_user_id and existing_user_id.get("email") != account["email"]:
            collision = await db.users.find_one({"email": account["email"]})
            if collision and collision.get("_id") != user_id:
                raise RuntimeError("A configured staff email is already assigned to another DentCare account")

        profile = {
            "email": account["email"],
            "name": account["name"],
            "fullName": account["name"],
            "role": role,
            "clinicId": clinic_id,
            "isActive": existing_user_id.get("isActive", True) if existing_user_id else True,
            "status": existing_user_id.get("status", "active") if existing_user_id else "active",
            "emailVerified": True,
            "createdAt": existing_user_id.get("createdAt", now) if existing_user_id else now,
            "updatedAt": now,
        }
        if existing_user_id:
            profile.update(existing_user_id.get("staffProfileOverrides", {}))
        if role == "dentist":
            profile.update({
                "specialization": account["specialization"],
                "degree": account["degree"],
                "experienceYears": account["experienceYears"],
                "consultationFeePKR": account["consultationFeePKR"],
                "weeklyTimings": account["weeklyTimings"],
                "bio": account["bio"],
                "avatar": account["avatar"],
                "avatarUrl": account["avatar"],
            })
        await db.users.update_one(
            {"_id": user_id},
            {"$set": profile, "$unset": {"clerkId": "", "clerkMetadataSyncPending": ""}},
            upsert=True,
        )
        await db.users_staff.update_one(
            {"role": role},
            {"$set": {
                "email": account["email"],
                "role": role,
                "passwordHash": hash_staff_password(account["password"]).decode("utf-8"),
                "updatedAt": now,
            }, "$setOnInsert": {"_id": user_id, "createdAt": now}},
            upsert=True,
        )
        legacy_profiles = await db.users.find({"role": {"$in": [role, "admin"]} if role == "administrator" else role}).to_list(length=None)
        for legacy_profile in legacy_profiles:
            if legacy_profile.get("_id") != user_id:
                await db.users.update_one(
                    {"_id": legacy_profile["_id"]},
                    {"$set": {"role": "legacy_staff", "isActive": False, "status": "deactivated", "updatedAt": now}, "$unset": {"clerkId": ""}},
                )
