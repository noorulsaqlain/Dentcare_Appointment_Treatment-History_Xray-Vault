import csv
from datetime import datetime, timezone
from io import StringIO
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from app.api.deps import require_roles
from app.database.connection import get_database
from app.schemas.base import serialize_doc
from app.schemas.management import ClinicSettingsInput, DoctorScheduleInput, ServiceInput, StaffProfileInput
from app.services.audit_service import log_audit_event
from app.services.record_access import clinic_scope
from app.services.reference_lookup import reference_ids, load_reference_map
from app.core.staff_auth import hash_staff_password, staff_accounts_from_settings

router = APIRouter(prefix="/admin", tags=["Admin management"], dependencies=[Depends(require_roles("administrator"))])

DEFAULT_HOURS = {
    day: ({"open": "10:00", "close": "18:00"} if day != "sunday" else {"closed": True})
    for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
}


@router.get("/services")
async def list_services(user: dict = Depends(require_roles("administrator", "dentist")), db: AsyncDatabase = Depends(get_database), active: bool | None = Query(None)):
    query = clinic_scope(user)
    if active is not None:
        query["isActive"] = active
    rows = await db.services.find(query).sort("name", 1).to_list(length=500)
    return {"success": True, "count": len(rows), "data": [serialize_doc(row) for row in rows]}


@router.post("/services", status_code=status.HTTP_201_CREATED)
async def create_service(data: ServiceInput, request: Request, user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    now = datetime.now(timezone.utc)
    row = {**data.model_dump(), "clinicId": user.get("clinicId"), "createdAt": now, "updatedAt": now}
    result = await db.services.insert_one(row)
    row["_id"] = result.inserted_id
    await log_audit_event(db, "CREATE_SERVICE", "Service", str(result.inserted_id), user, {"name": data.name}, request.client.host if request.client else None)
    return {"success": True, "data": serialize_doc(row)}


@router.put("/services/{service_id}")
async def update_service(service_id: str, data: ServiceInput, request: Request, user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    if not ObjectId.is_valid(service_id):
        raise HTTPException(status_code=404, detail="Service not found")
    row = await db.services.find_one_and_update(clinic_scope(user, {"_id": ObjectId(service_id)}),
        {"$set": {**data.model_dump(), "updatedAt": datetime.now(timezone.utc)}}, return_document=True)
    if not row:
        raise HTTPException(status_code=404, detail="Service not found")
    await log_audit_event(db, "UPDATE_SERVICE", "Service", service_id, user, {"name": data.name}, request.client.host if request.client else None)
    return {"success": True, "data": serialize_doc(row)}


@router.delete("/services/{service_id}")
async def archive_service(service_id: str, request: Request, user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    if not ObjectId.is_valid(service_id):
        raise HTTPException(status_code=404, detail="Service not found")
    row = await db.services.find_one_and_update(clinic_scope(user, {"_id": ObjectId(service_id)}),
        {"$set": {"isActive": False, "updatedAt": datetime.now(timezone.utc)}}, return_document=True)
    if not row:
        raise HTTPException(status_code=404, detail="Service not found")
    await log_audit_event(db, "ARCHIVE_SERVICE", "Service", service_id, user, {}, request.client.host if request.client else None)
    return {"success": True, "data": serialize_doc(row)}


@router.get("/clinic-settings")
async def get_clinic_settings(user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    clinic = await db.clinics.find_one({"_id": str(user.get("clinicId"))}) or {}
    return {"success": True, "data": serialize_doc({**clinic, "weeklyHours": clinic.get("weeklyHours") or DEFAULT_HOURS, "holidays": clinic.get("holidays") or []})}


@router.put("/clinic-settings")
async def save_clinic_settings(data: ClinicSettingsInput, request: Request, user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    clinic_id = str(user.get("clinicId"))
    row = await db.clinics.find_one_and_update({"_id": clinic_id}, {"$set": {**data.model_dump(exclude_unset=True, exclude_none=True),
        "updatedAt": datetime.now(timezone.utc)}}, upsert=False, return_document=True)
    if not row:
        raise HTTPException(status_code=404, detail="Clinic not found")
    await log_audit_event(db, "UPDATE_CLINIC_SETTINGS", "Clinic", clinic_id, user, {"fields": sorted(data.model_fields_set)}, request.client.host if request.client else None)
    return {"success": True, "data": serialize_doc(row)}


@router.get("/closure-impact")
async def closure_impact(date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    from datetime import timedelta
    try:
        start = datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date") from None
    rows = await db.appointments.find(clinic_scope(user, {"date": {"$gte": start, "$lt": start + timedelta(days=1)},
        "status": {"$in": ["scheduled", "confirmed"]}}),
        {"startTime": 1, "endTime": 1, "status": 1, "patient": 1, "patientId": 1}).sort("startTime", 1).to_list(length=500)
    patients = await load_reference_map(db.patients, reference_ids(rows, "patient", "patientId"),
        clinic_scope(user), {"name": 1, "firstName": 1, "lastName": 1})
    result = []
    for row in rows:
        patient = patients.get(row.get("patient") or row.get("patientId")) or {}
        name = patient.get("name") or " ".join(filter(None, [patient.get("firstName"), patient.get("lastName")]))
        result.append({**serialize_doc(row), "patientName": name})
    return {"success": True, "data": result}


@router.get("/doctor-schedules")
async def list_doctor_schedules(user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    rows = await db.users.find(clinic_scope(user, {"role": "dentist", "isActive": True}),
        {"name": 1, "availability": 1, "leaveDates": 1}).sort("name", 1).to_list(length=500)
    return {"success": True, "data": [serialize_doc(row) for row in rows]}


@router.put("/doctor-schedules/{doctor_id}")
async def save_doctor_schedule(doctor_id: str, data: DoctorScheduleInput, request: Request,
    user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    if not ObjectId.is_valid(doctor_id):
        raise HTTPException(status_code=404, detail="Doctor not found")
    row = await db.users.find_one_and_update(clinic_scope(user, {"_id": ObjectId(doctor_id), "role": "dentist"}),
        {"$set": {**data.model_dump(), "updatedAt": datetime.now(timezone.utc)}}, return_document=True)
    if not row:
        raise HTTPException(status_code=404, detail="Doctor not found")
    await log_audit_event(db, "UPDATE_DOCTOR_SCHEDULE", "User", doctor_id, user,
        {"fields": ["availability", "leaveDates"]}, request.client.host if request.client else None)
    return {"success": True, "data": serialize_doc({key: row.get(key) for key in ("_id", "name", "availability", "leaveDates")})}


@router.put("/users/{user_id}/profile")
async def update_staff_profile(user_id: str, data: StaffProfileInput, request: Request, user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=404, detail="Staff profile not found")
    staff = await db.users.find_one(clinic_scope(user, {"_id": ObjectId(user_id), "role": {"$in": ["administrator", "dentist"]}}))
    if not staff:
        raise HTTPException(status_code=404, detail="Staff profile not found")
    patch = {key: value for key, value in data.model_dump(exclude_unset=True).items() if value is not None}
    if "name" in patch:
        patch["fullName"] = patch["name"]
    if not patch:
        return {"success": True, "data": serialize_doc(staff)}
    overrides = {**staff.get("staffProfileOverrides", {}), **patch}
    row = await db.users.find_one_and_update({"_id": ObjectId(user_id)}, {"$set": {**patch, "staffProfileOverrides": overrides,
        "updatedAt": datetime.now(timezone.utc)}}, return_document=True)
    await log_audit_event(db, "UPDATE_STAFF_PROFILE", "User", user_id, user, {"fields": sorted(patch)}, request.client.host if request.client else None)
    return {"success": True, "data": serialize_doc(row)}


@router.post("/users/{user_id}/reset-password")
async def reset_staff_password(user_id: str, request: Request, user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=404, detail="Staff account not found")
    profile = await db.users.find_one(clinic_scope(user, {"_id": ObjectId(user_id), "role": {"$in": ["administrator", "dentist"]}}))
    if not profile:
        raise HTTPException(status_code=404, detail="Staff account not found")
    configured = next((item for item in staff_accounts_from_settings() if item["role"] == profile["role"]), None)
    if not configured:
        raise HTTPException(status_code=409, detail="No environment-managed credential is configured for this account")
    now = datetime.now(timezone.utc)
    await db.users_staff.update_one({"role": profile["role"]}, {"$set": {"passwordHash": hash_staff_password(configured["password"]).decode("utf-8"), "passwordUpdatedAt": now, "updatedAt": now}})
    await log_audit_event(db, "RESET_STAFF_PASSWORD", "User", user_id, user, {"role": profile["role"]}, request.client.host if request.client else None)
    return {"success": True, "message": "The account password was reset to its environment-managed value."}


def _csv_cell(value):
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@router.get("/exports/{kind}.csv")
async def export_records(kind: str, request: Request, user: dict = Depends(require_roles("administrator")), db: AsyncDatabase = Depends(get_database)):
    output = StringIO(newline="")
    writer = csv.writer(output)
    if kind == "appointments":
        writer.writerow(["Date", "Start", "End", "Patient", "Phone", "Dentist", "Type", "Status", "Check-in"])
        rows = await db.appointments.find(clinic_scope(user)).sort([("date", 1), ("startTime", 1)]).to_list(length=50000)
        for row in rows:
            patient = await db.patients.find_one(clinic_scope(user, {"_id": row.get("patient") or row.get("patientId")})) or {}
            dentist = await db.users.find_one(clinic_scope(user, {"_id": row.get("dentist") or row.get("dentistId")})) or {}
            writer.writerow([_csv_cell(row.get("date")), _csv_cell(row.get("startTime")), _csv_cell(row.get("endTime")),
                _csv_cell(patient.get("name") or f"{patient.get('firstName', '')} {patient.get('lastName', '')}".strip()),
                _csv_cell(patient.get("phone")), _csv_cell(dentist.get("name")), _csv_cell(row.get("type")), _csv_cell(row.get("status")), _csv_cell(row.get("checkInStatus", "not-arrived"))])
    elif kind == "patients":
        writer.writerow(["Patient number", "Name", "First name", "Last name", "Phone", "Email", "Date of birth", "Gender", "Status"])
        rows = await db.patients.find(clinic_scope(user)).sort("createdAt", 1).to_list(length=50000)
        for row in rows:
            writer.writerow([_csv_cell(row.get("patientNumber")), _csv_cell(row.get("name") or f"{row.get('firstName', '')} {row.get('lastName', '')}".strip()),
                _csv_cell(row.get("firstName")), _csv_cell(row.get("lastName")),
                _csv_cell(row.get("phone")), _csv_cell(row.get("email")), _csv_cell(row.get("dateOfBirth")), _csv_cell(row.get("gender")), _csv_cell(row.get("status", "active"))])
    else:
        raise HTTPException(status_code=404, detail="Export type not found")
    await log_audit_event(db, "EXPORT_CSV", kind.title(), kind, user, {}, request.client.host if request.client else None)
    return Response(content="\ufeff" + output.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f"attachment; filename=dentcare-{kind}.csv"})
