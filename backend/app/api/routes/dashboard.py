from datetime import datetime, timezone
from typing import Dict, Any
from bson import ObjectId
from fastapi import APIRouter, Depends, status
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import get_current_user
from app.schemas.base import serialize_doc

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", status_code=status.HTTP_200_OK)
async def get_dashboard_stats(
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
) -> Dict[str, Any]:
    """Aggregates real-time clinic statistics for the dashboard."""
    clinic_id = current_user.get("clinicId")
    clinic_filter: Dict[str, Any] = {}
    if clinic_id and ObjectId.is_valid(clinic_id):
        clinic_filter["clinicId"] = ObjectId(clinic_id)

    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Counts
    total_patients = await db.patients.count_documents(clinic_filter)
    
    appt_today_filter = clinic_filter.copy()
    appt_today_filter["date"] = today_str
    today_appointments = await db.appointments.count_documents(appt_today_filter)

    treatments_pending_filter = clinic_filter.copy()
    treatments_pending_filter["status"] = {"$ne": "completed"}
    pending_treatments = await db.treatments.count_documents(treatments_pending_filter)

    # Revenue pipeline
    pipeline = [
        {"$match": {**clinic_filter, "status": "completed"}},
        {"$group": {"_id": None, "totalRevenue": {"$sum": "$cost.finalAmount"}}}
    ]
    revenue_cursor = db.treatments.aggregate(pipeline)
    revenue_res = await revenue_cursor.to_list(length=1)
    total_revenue = revenue_res[0]["totalRevenue"] if revenue_res else 0.0

    # Recent appointments
    recent_appts = await db.appointments.find(clinic_filter).sort("createdAt", -1).limit(5).to_list(length=5)
    populated_appts = []
    for appt in recent_appts:
        serialized = serialize_doc(appt)
        if "patientId" in appt and isinstance(appt["patientId"], ObjectId):
            pat = await db.patients.find_one({"_id": appt["patientId"]}, {"name": 1, "phone": 1})
            if pat:
                serialized["patient"] = serialize_doc(pat)
        populated_appts.append(serialized)

    return {
        "success": True,
        "data": {
            "totalPatients": total_patients,
            "todayAppointments": today_appointments,
            "pendingTreatments": pending_treatments,
            "totalRevenue": total_revenue,
            "recentAppointments": populated_appts
        }
    }
