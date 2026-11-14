from datetime import datetime, time, timezone
from typing import Optional
import re
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.asynchronous.database import AsyncDatabase
from app.api.deps import require_roles
from app.database.connection import get_database
from app.schemas.base import serialize_doc
from app.services.record_access import clinic_scope

router = APIRouter(
    prefix="/admin/audit-log",
    tags=["Audit Log"],
    dependencies=[Depends(require_roles("administrator"))],
)


def parse_date(value: Optional[str], end_of_day: bool = False) -> Optional[datetime]:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        if end_of_day and len(value) <= 10:
            parsed = datetime.combine(parsed.date(), time.max, tzinfo=timezone.utc)
        return parsed
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid audit date filter") from exc


@router.get("", status_code=status.HTTP_200_OK)
async def list_audit_events(
    action: Optional[str] = Query(None, max_length=80),
    entity: Optional[str] = Query(None, max_length=80),
    user: Optional[str] = Query(None, max_length=120),
    startDate: Optional[str] = Query(None),
    endDate: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
    current_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_database),
):
    query = {}
    if action:
        query["action"] = {"$regex": re.escape(action), "$options": "i"}
    if entity:
        query["entity"] = {"$regex": re.escape(entity), "$options": "i"}
    if user:
        if ObjectId.is_valid(user):
            query["userId"] = ObjectId(user)
        else:
            query["userName"] = {"$regex": re.escape(user), "$options": "i"}
    start = parse_date(startDate)
    end = parse_date(endDate, end_of_day=True)
    if start or end:
        query["timestamp"] = {}
        if start:
            query["timestamp"]["$gte"] = start
        if end:
            query["timestamp"]["$lte"] = end

    scoped_query = clinic_scope(current_user, query)
    total = await db.audit_logs.count_documents(scoped_query)
    cursor = db.audit_logs.find(scoped_query).sort("timestamp", -1).skip((page - 1) * limit).limit(limit)
    events = await cursor.to_list(length=limit)
    return {
        "success": True,
        "data": [serialize_doc(event) for event in events],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "totalPages": (total + limit - 1) // limit,
        },
    }
