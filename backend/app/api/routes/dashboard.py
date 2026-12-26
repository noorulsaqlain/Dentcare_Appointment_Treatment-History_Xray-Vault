from datetime import datetime, timedelta
import asyncio
from typing import Dict, Any
from bson import ObjectId
from fastapi import APIRouter, Depends, status
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import require_roles
from app.schemas.base import serialize_doc
from app.services.record_access import clinic_scope, get_assigned_patient_ids, patient_scope, clinical_patient_scope, record_id_values
from app.services.appointment_conflicts import _clinic_timezone

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def role_scoped_query(
    user: dict,
    query: Dict[str, Any],
    fields: tuple[str, ...],
    references: list[Any] | None = None,
) -> Dict[str, Any]:
    """Apply clinic isolation and dentist ownership/assignment filters to aggregates."""
    scoped = clinic_scope(user, query)
    if user.get("role") != "dentist":
        return scoped
    dentist_fields = {"dentist", "dentistId"}
    if references is None:
        references = record_id_values(user.get("id")) if set(fields).issubset(dentist_fields) else []
    if not references:
        return {"$and": [scoped, {"_id": {"$exists": False}}]}
    return {
        "$and": [
            scoped,
            {"$or": [{field: {"$in": references}} for field in fields]},
        ]
    }


@router.get("/stats", status_code=status.HTTP_200_OK)
async def get_dashboard_stats(
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
) -> Dict[str, Any]:
    """Aggregates real-time clinic statistics matching exact Express dashboard controller."""
    today = datetime.now(_clinic_timezone())
    start_of_day = datetime(today.year, today.month, today.day)
    end_of_day = start_of_day + timedelta(days=1)
    start_of_week = start_of_day - timedelta(days=start_of_day.weekday())
    start_of_month = start_of_day.replace(day=1)
    next_month = (start_of_month.replace(day=28) + timedelta(days=4)).replace(day=1)
    month_range = {"$gte": start_of_month, "$lt": next_month}

    assigned_patient_references = None
    if current_user.get("role") == "dentist":
        assigned_patients = await get_assigned_patient_ids(db, current_user)
        assigned_patient_references = [reference for patient_id in assigned_patients for reference in record_id_values(patient_id)]

    (
        total_patients, total_appointments_today, upcoming_appointments_count, total_dentists,
        total_treatments, completed_treatments, active_treatments, total_xrays,
        appointments_this_week, appointments_this_month, month_no_shows, month_completed,
    ) = await asyncio.gather(
        db.patients.count_documents(await clinical_patient_scope(db, current_user)),
        db.appointments.count_documents(role_scoped_query(current_user, {
            "date": {"$gte": start_of_day, "$lt": end_of_day}
        }, ("dentist", "dentistId"))),
        db.appointments.count_documents(role_scoped_query(current_user, {
            "date": {"$gte": start_of_day}, "status": {"$in": ["scheduled", "confirmed"]}
        }, ("dentist", "dentistId"))),
        db.users.count_documents(clinic_scope(current_user, {"role": "dentist", "isActive": True})),
        db.treatments.count_documents(role_scoped_query(current_user, {}, ("patient", "patientId"), assigned_patient_references)),
        db.treatments.count_documents(role_scoped_query(current_user, {"status": "completed"}, ("patient", "patientId"), assigned_patient_references)),
        db.treatments.count_documents(role_scoped_query(current_user, {"status": {"$in": ["planned", "in-progress"]}}, ("patient", "patientId"), assigned_patient_references)),
        db.xrays.count_documents(role_scoped_query(current_user, {}, ("patient", "patientId"), assigned_patient_references)),
        db.appointments.count_documents(role_scoped_query(current_user, {"date": {"$gte": start_of_week, "$lt": start_of_week + timedelta(days=7)}}, ("dentist", "dentistId"))),
        db.appointments.count_documents(role_scoped_query(current_user, {"date": month_range}, ("dentist", "dentistId"))),
        db.appointments.count_documents(role_scoped_query(current_user, {"date": month_range, "status": "no-show"}, ("dentist", "dentistId"))),
        db.appointments.count_documents(role_scoped_query(current_user, {"date": month_range, "status": "completed"}, ("dentist", "dentistId"))),
    )
    month_key = today.strftime("%Y-%m")
    revenue_pipeline = [
        {"$match": clinic_scope(current_user)},
        {"$unwind": {"path": "$payments", "preserveNullAndEmptyArrays": False}},
        {"$project": {"month": {"$substrBytes": [{"$ifNull": ["$payments.date", ""]}, 0, 7]}, "amount": {"$ifNull": ["$payments.amount", 0]}}},
        {"$match": {"month": month_key}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}},
    ]
    revenue_cursor = await db.invoices.aggregate(revenue_pipeline) if current_user.get("role") in {"administrator", "receptionist"} else None
    revenue_rows = await revenue_cursor.to_list(length=1) if revenue_cursor is not None else []

    return {
        "success": True,
        "data": {
            "totalPatients": total_patients,
            "totalAppointmentsToday": total_appointments_today,
            "appointmentsThisWeek": appointments_this_week,
            "appointmentsThisMonth": appointments_this_month,
            "monthlyNoShowRate": round(100 * month_no_shows / (month_no_shows + month_completed), 1) if month_no_shows + month_completed else None,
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
    appointment_query = role_scoped_query(current_user, {}, ("dentist", "dentistId"))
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
    assigned_patient_references = None
    if current_user.get("role") == "dentist":
        assigned_patients = await get_assigned_patient_ids(db, current_user)
        assigned_patient_references = [reference for patient_id in assigned_patients for reference in record_id_values(patient_id)]
    pipeline = [
        {"$match": role_scoped_query(current_user, {}, ("patient", "patientId"), assigned_patient_references)},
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
    cursor = await db.treatments.aggregate(pipeline)
    trends = await cursor.to_list(length=24)
    return {"success": True, "data": trends}


@router.get("/appointments-by-status", status_code=status.HTTP_200_OK)
async def get_appointments_by_status(
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
) -> Dict[str, Any]:
    """Aggregation of appointments grouped by status."""
    pipeline = [
        {"$match": role_scoped_query(current_user, {}, ("dentist", "dentistId"))},
        {"$group": {"_id": "$status", "count": {"$sum": 1}}}
    ]
    cursor = await db.appointments.aggregate(pipeline)
    status_counts = await cursor.to_list(length=20)
    return {"success": True, "data": status_counts}


@router.get("/revenue-trends", status_code=status.HTTP_200_OK)
async def get_revenue_trends(
    current_user: dict = Depends(require_roles("administrator", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
) -> Dict[str, Any]:
    """Returns recorded invoice payments for the current and previous five months."""
    current = datetime.now(_clinic_timezone())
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
    cursor = await db.invoices.aggregate(pipeline)
    rows = await cursor.to_list(length=6)
    totals = {row["_id"]: row["revenue"] for row in rows}
    return {"success": True, "data": [{"month": key, "revenue": round(float(totals.get(key, 0)), 2)} for key in month_keys]}
