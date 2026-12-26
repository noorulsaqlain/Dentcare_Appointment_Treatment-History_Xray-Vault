from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase
from app.api.deps import get_current_user
from app.database.connection import get_database
from app.schemas.base import serialize_doc
from app.services.record_access import clinic_scope

router = APIRouter(prefix="/services", tags=["Services"])


@router.get("")
async def list_clinic_services(user: dict = Depends(get_current_user), db: AsyncDatabase = Depends(get_database)):
    rows = await db.services.find(clinic_scope(user, {"isActive": True})).sort("name", 1).to_list(length=500)
    return {"success": True, "count": len(rows), "data": [serialize_doc(row) for row in rows]}
