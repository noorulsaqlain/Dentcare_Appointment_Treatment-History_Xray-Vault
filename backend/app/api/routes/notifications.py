from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.asynchronous.database import AsyncDatabase
from app.api.deps import get_current_user
from app.database.connection import get_database
from app.schemas.base import serialize_doc
from app.services.notification_service import list_notifications, mark_notification_read
from datetime import datetime, timezone
from app.services.record_access import clinic_scope

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
async def get_notifications(page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
                           user: dict = Depends(get_current_user), db: AsyncDatabase = Depends(get_database)):
    return await list_notifications(db, user, page, limit)


@router.put("/{notification_id}/read")
async def read_notification(notification_id: str, user: dict = Depends(get_current_user), db: AsyncDatabase = Depends(get_database)):
    row = await mark_notification_read(db, notification_id, user)
    if not row:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"success": True, "data": serialize_doc(row)}


@router.put("/read-all")
async def read_all_notifications(user: dict = Depends(get_current_user), db: AsyncDatabase = Depends(get_database)):
    result = await db.notifications.update_many(clinic_scope(user, {"userId": str(user.get("id")), "read": False}),
                                                {"$set": {"read": True, "updatedAt": datetime.now(timezone.utc)}})
    return {"success": True, "updated": result.modified_count}
