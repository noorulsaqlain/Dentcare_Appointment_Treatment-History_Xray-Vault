from datetime import datetime, timezone
from typing import Any, Dict, Optional
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from app.services.record_access import clinic_scope
from app.schemas.base import serialize_doc


async def create_notification(db: AsyncDatabase, user_id: Any, clinic_id: str, title: str, message: str, kind: str = "info", entity_id: Optional[str] = None):
    if not user_id:
        return
    now = datetime.now(timezone.utc)
    doc = {"userId": str(user_id), "clinicId": str(clinic_id), "title": title, "message": message,
           "type": kind, "read": False, "entityId": entity_id, "createdAt": now, "updatedAt": now}
    await db.notifications.insert_one(doc)


async def notify_appointment_parties(db, appointment: dict, patient: dict, title: str, message: str, kind="appointment"):
    clinic_id = appointment.get("clinicId")
    patient_user_id = patient.get("userId")
    if not patient_user_id and patient.get("clerkUserId"):
        user = await db.users.find_one({"clerkId": patient["clerkUserId"]}, {"_id": 1})
        patient_user_id = user.get("_id") if user else None
    await create_notification(db, patient_user_id, clinic_id, title, message, kind, str(appointment.get("_id", "")))
    dentist_id = appointment.get("dentist") or appointment.get("dentistId")
    await create_notification(db, dentist_id, clinic_id, title, message, kind, str(appointment.get("_id", "")))


async def list_notifications(db: AsyncDatabase, user: Dict[str, Any], page: int = 1, limit: int = 20):
    query = clinic_scope(user, {"userId": str(user.get("id"))})
    total = await db.notifications.count_documents(query)
    rows = await db.notifications.find(query).sort("createdAt", -1).skip((page - 1) * limit).limit(limit).to_list(length=limit)
    unread = await db.notifications.count_documents({**query, "read": False})
    return {"success": True, "count": len(rows), "unread": unread,
            "pagination": {"page": page, "limit": limit, "total": total, "totalPages": (total + limit - 1) // limit},
            "data": [serialize_doc(row) for row in rows]}


async def mark_notification_read(db: AsyncDatabase, notification_id: str, user: Dict[str, Any]):
    if not ObjectId.is_valid(notification_id):
        return None
    return await db.notifications.find_one_and_update(
        clinic_scope(user, {"_id": ObjectId(notification_id), "userId": str(user.get("id"))}),
        {"$set": {"read": True, "updatedAt": datetime.now(timezone.utc)}}, return_document=True)
