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
        user_obj_id = ObjectId(user["id"]) if ObjectId.is_valid(user.get("id", "")) else None
        clinic_id = user.get("clinicId")
        clinic_obj_id = ObjectId(clinic_id) if clinic_id and ObjectId.is_valid(clinic_id) else None

        audit_entry = {
            "action": action,
            "entity": entity,
            "entityId": str(entity_id),
            "userId": user_obj_id,
            "userName": user.get("name", "Unknown"),
            "userRole": user.get("role", "Unknown"),
            "clinicId": clinic_obj_id,
            "details": details or {},
            "ipAddress": ip_address,
            "userAgent": user_agent,
            "timestamp": datetime.now(timezone.utc)
        }
        await db.audit_logs.insert_one(audit_entry)
    except Exception as e:
        logger.error("Failed to write audit log event: %s", e)
