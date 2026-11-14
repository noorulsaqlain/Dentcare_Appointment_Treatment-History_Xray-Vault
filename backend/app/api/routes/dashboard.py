from datetime import datetime, timezone
from typing import Dict, Any, List
from bson import ObjectId
from fastapi import APIRouter, Depends, status
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import get_current_user, require_roles
from app.schemas.base import serialize_doc
from app.services.record_access import clinic_scope

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", status_code=status.HTTP_200_OK)
async def get_dashboard_stats(
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
) -> Dict[str, Any]:
    """Aggregates real-time clinic statistics matching exact Express dashboard controller."""
    today = datetime.now(timezone.utc)
    start_of_day = datetime(today.year, today.month, today.day)
    end_of_day = start_of_day.replace(hour=23, minute=59, second=59)

    total_patients = await db.patients.count_documents(clinic_scope(current_user))
    
    total_appointments_today = await db.appointments.count_documents(clinic_scope(current_user, {
        "date": {"$gte": start_of_day, "$lte": end_of_day}
    }))
    
    upcoming_appointments_count = await db.appointments.count_documents(clinic_scope(current_user, {
        "date": {"$gte": start_of_day},
        "status": {"$in": ["scheduled", "confirmed"]}
    }))
    
    total_dentists = await db.users.count_documents(clinic_scope(current_user, {"role": "dentist", "isActive": True}))
    total_treatments = await db.treatments.count_documents(clinic_scope(current_user))
    completed_treatments = await db.treatments.count_documents(clinic_scope(current_user, {"status": "completed"}))
    active_treatments = await db.treatments.count_documents(clinic_scope(current_user, {"status": {"$in": ["planned", "in-progress"]}}))
    total_xrays = await db.xrays.count_documents(clinic_scope(current_user))
    month_key = today.strftime("%Y-%m")
    revenue_pipeline = [
        {"$match": clinic_scope(current_user)},
        {"$unwind": {"path": "$payments", "preserveNullAndEmptyArrays": False}},
        {"$project": {"month": {"$substrBytes": [{"$ifNull": ["$payments.date", ""]}, 0, 7]}, "amount": {"$ifNull": ["$payments.amount", 0]}}},
        {"$match": {"month": month_key}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}},
    ]
    revenue_rows = await db.invoices.aggregate(revenue_pipeline).to_list(length=1)

    return {
        "success": True,
        "data": {
            "totalPatients": total_patients,
            "totalAppointmentsToday": total_appointments_today,
            "upcomingAppointmentsCount": upcoming_appointments_count,
            "totalDentists": total_dentists,
            "totalTreatments": total_treatments,
            "completedTreatments": completed_treatments,
            "activeTreatments": active_treatments,
            "monthlyRevenue": revenue_rows[0]["total"] if revenue_rows else 0,
            "totalXRays": total_xrays
        }
    }


@router.get("/recent-appointments", status_code=status.HTTP_200_OK)
async def get_recent_appointments(
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
) -> Dict[str, Any]:
    """Retrieves 10 most recent appointments populated with patient and dentist."""
    appointment_query = clinic_scope(current_user)
    if current_user.get("role") == "dentist" and ObjectId.is_valid(current_user.get("id", "")):
        appointment_query = {"$and": [appointment_query, {"$or": [{"dentist": ObjectId(current_user["id"])}, {"dentistId": ObjectId(current_user["id"])}]}]}
    raw_appts = await db.appointments.find(appointment_query).sort("createdAt", -1).limit(10).to_list(length=10)
    results = []
    for appt in raw_appts:
        serialized = serialize_doc(appt)
        pat_id = appt.get("patient") or appt.get("patientId")
        if pat_id and isinstance(pat_id, ObjectId):
            pat = await db.patients.find_one(clinic_scope(current_user, {"_id": pat_id}), {"firstName": 1, "lastName": 1, "name": 1})
            if pat:
                pat_ser = serialize_doc(pat)
                first = pat.get("firstName", "")
                last = pat.get("lastName", "")
                pat_ser["fullName"] = f"{first} {last}".strip() if (first or last) else pat.get("name", "")
                serialized["patient"] = pat_ser

        dent_id = appt.get("dentist") or appt.get("dentistId")
        if dent_id and isinstance(dent_id, ObjectId):
            dent = await db.users.find_one({"_id": dent_id}, {"name": 1})
            if dent:
                serialized["dentist"] = serialize_doc(dent)
        results.append(serialized)

    return {"success": True, "data": results}


@router.get("/treatment-trends", status_code=status.HTTP_200_OK)
async def get_treatment_trends(
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
) -> Dict[str, Any]:
    """Monthly aggregation of treatments over past 6 months."""
    pipeline = [
        {"$match": clinic_scope(current_user)},
        {
            "$group": {
                "_id": {
                    "year": {"$year": "$createdAt"},
                    "month": {"$month": "$createdAt"}
                },
                "count": {"$sum": 1},
                "completed": {
                    "$sum": {"$cond": [{"$eq": ["$status", "completed"]}, 1, 0]}
                }
            }
        },
        {"$sort": {"_id.year": 1, "_id.month": 1}}
    ]
    cursor = db.treatments.aggregate(pipeline)
    trends = await cursor.to_list(length=24)
    return {"success": True, "data": trends}


@router.get("/appointments-by-status", status_code=status.HTTP_200_OK)
async def get_appointments_by_status(
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
) -> Dict[str, Any]:
    """Aggregation of appointments grouped by status."""
    pipeline = [
        {"$match": clinic_scope(current_user)},
        {"$group": {"_id": "$status", "count": {"$sum": 1}}}
    ]
    cursor = db.appointments.aggregate(pipeline)
    status_counts = await cursor.to_list(length=20)
    return {"success": True, "data": status_counts}


@router.get("/revenue-trends", status_code=status.HTTP_200_OK)
async def get_revenue_trends(
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
) -> Dict[str, Any]:
    """Returns recorded invoice payments for the current and previous five months."""
    current = datetime.now(timezone.utc)
    month_keys = []
    year, month = current.year, current.month
    for _ in range(6):
        month_keys.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            year -= 1
            month = 12
    month_keys.reverse()

    pipeline = [
        {"$match": clinic_scope(current_user)},
        {"$unwind": {"path": "$payments", "preserveNullAndEmptyArrays": False}},
        {"$project": {"month": {"$substrBytes": [{"$ifNull": ["$payments.date", ""]}, 0, 7]}, "amount": {"$ifNull": ["$payments.amount", 0]}}},
        {"$match": {"month": {"$in": month_keys}}},
        {"$group": {"_id": "$month", "revenue": {"$sum": "$amount"}}},
    ]
    rows = await db.invoices.aggregate(pipeline).to_list(length=6)
    totals = {row["_id"]: row["revenue"] for row in rows}
    return {"success": True, "data": [{"month": key, "revenue": round(float(totals.get(key, 0)), 2)} for key in month_keys]}
