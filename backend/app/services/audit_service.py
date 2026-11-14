from datetime import datetime, timezone
from typing import Any, Dict, Optional
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
import logging

logger = logging.getLogger("dentcare.audit")


async def log_audit_event(
    db: AsyncDatabase,
    action: str,
    entity: str,
    entity_id: str,
    user: Dict[str, Any],
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
) -> None:
    """
    Persists an audit log entry for HIPAA/SOC2 compliance and administrative oversight.
    """
    try:
        raw_user_id = user.get("id") or user.get("_id")
        if isinstance(raw_user_id, ObjectId):
            user_obj_id = raw_user_id
        elif ObjectId.is_valid(str(raw_user_id or "")):
            user_obj_id = ObjectId(str(raw_user_id))
        else:
            user_obj_id = None
        clinic_id = user.get("clinicId")
        created_at = datetime.now(timezone.utc)

        audit_entry = {
            "action": action,
            "entity": entity,
            "entityId": str(entity_id),
            "userId": user_obj_id,
            "performedBy": user_obj_id,
            "userName": user.get("name", "Unknown"),
            "userRole": user.get("role", "Unknown"),
            "role": user.get("role", "Unknown"),
            "clinicId": str(clinic_id) if clinic_id else None,
            "details": details or {},
            "ipAddress": ip_address,
            "userAgent": user_agent,
            "timestamp": created_at,
            "createdAt": created_at,
        }
        await db.audit_logs.insert_one(audit_entry)
    except Exception as exc:
        logger.error("Failed to write audit log event (%s)", type(exc).__name__)
