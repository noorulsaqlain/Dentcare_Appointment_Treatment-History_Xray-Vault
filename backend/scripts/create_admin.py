"""Bootstrap the first DentCare administrator for an existing Clerk account.

Usage (from backend): python scripts/create_admin.py administrator@example.com
The account must already exist in Clerk and have a verified email. This script
never handles or stores a password.
"""
import argparse
import asyncio
import logging
from datetime import datetime, timezone

from fastapi import HTTPException
from pymongo import ReturnDocument

from app.core.clerk import fetch_clerk_user_by_email, update_clerk_public_metadata
from app.core.config import settings
from app.database.connection import close_mongo_connection, connect_to_mongo, ensure_default_clinic, get_database
from app.repositories import user_repo
from app.services.audit_service import log_audit_event

logger = logging.getLogger("dentcare.bootstrap_admin")


async def bootstrap_admin(email: str) -> None:
    if not settings.CLERK_SECRET_KEY:
        raise RuntimeError("CLERK_SECRET_KEY is not configured in backend/.env")
    await connect_to_mongo()
    try:
        db = get_database()
        clerk_user = await fetch_clerk_user_by_email(email)
        if not clerk_user:
            raise RuntimeError("No Clerk user was found. Create and verify this account in Clerk, then rerun the command.")

        addresses = clerk_user.get("email_addresses", [])
        primary_id = clerk_user.get("primary_email_address_id")
        primary = next((item for item in addresses if item.get("id") == primary_id), None)
        if primary is None:
            primary = next((item for item in addresses if str(item.get("email_address", "")).lower() == email.lower()), None)
        verification = (primary or {}).get("verification") or {}
        if not primary or verification.get("status") != "verified":
            raise RuntimeError("Verify the Clerk email before bootstrapping this account as an administrator.")

        clinic = await ensure_default_clinic(db)
        clerk_id = clerk_user.get("id")
        name = f"{clerk_user.get('first_name') or ''} {clerk_user.get('last_name') or ''}".strip()
        user = await user_repo.upsert_user_from_clerk(
            db=db,
            clerk_id=clerk_id,
            email=primary.get("email_address"),
            name=name,
            avatar=clerk_user.get("image_url"),
            default_role="administrator",
            clinic_id=str(clinic["_id"]),
            first_name=clerk_user.get("first_name"),
            last_name=clerk_user.get("last_name"),
            email_verified=True,
        )
        user = await db.users.find_one_and_update(
            {"_id": user["_id"]},
            {"$set": {
                "role": "administrator",
                "clinicId": str(clinic["_id"]),
                "isActive": True,
                "status": "active",
                "updatedAt": datetime.now(timezone.utc),
            }},
            return_document=ReturnDocument.AFTER,
        )
        await update_clerk_public_metadata(
            clerk_id,
            {"role": "administrator", "clinicId": str(clinic["_id"]), "isActive": True},
        )
        await log_audit_event(
            db=db,
            action="BOOTSTRAP_ADMIN",
            entity="User",
            entity_id=str(user["_id"]),
            user=user,
            details={"source": "explicit_bootstrap_script"},
        )
        print("Administrator bootstrap completed. Sign out, sign in again, and open the Admin workspace.")
    except HTTPException as exc:
        raise RuntimeError(exc.detail) from None
    finally:
        await close_mongo_connection()


def main() -> None:
    parser = argparse.ArgumentParser(description="Set an existing verified Clerk user as the first DentCare administrator.")
    parser.add_argument("email", help="Email of the existing, verified Clerk user")
    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO), format="%(levelname)s: %(message)s")
    try:
        asyncio.run(bootstrap_admin(args.email.strip().lower()))
    except Exception as exc:
        logger.error("administrator_bootstrap_failed exception_type=%s", type(exc).__name__)
        if isinstance(exc, RuntimeError):
            print(str(exc))
        else:
            print("Bootstrap failed because a configured service or database operation was unavailable. Details were redacted.")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
