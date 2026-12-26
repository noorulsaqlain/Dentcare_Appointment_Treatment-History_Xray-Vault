from typing import Optional
from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, Request, status, Query, HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import get_current_user, require_roles
from app.schemas.appointment import AppointmentCreateSchema, AppointmentUpdateSchema, AppointmentStatusUpdateSchema
from app.schemas.management import RescheduleInput, CheckInInput, WeeklyAvailabilityInput, ClinicHoursInput
from app.services import appointment_service
from app.services.record_access import get_linked_patient, is_same_record_id, clinic_scope

router = APIRouter(prefix="/appointments", tags=["Appointments"])


@router.get("/availability", status_code=status.HTTP_200_OK)
async def available_slots(date: str = Query(..., min_length=10, max_length=32), dentistId: Optional[str] = Query(None),
                         duration: int = Query(30, ge=5, le=480), current_user: dict = Depends(get_current_user),
                         db: AsyncDatabase = Depends(get_database)):
    return await appointment_service.get_available_slots(db, current_user, date, dentistId, duration)


@router.put("/my-availability", status_code=status.HTTP_200_OK)
async def update_my_availability(data: WeeklyAvailabilityInput, current_user: dict = Depends(require_roles("dentist")),
                                 db: AsyncDatabase = Depends(get_database)):
    try:
        ClinicHoursInput(weeklyHours=data.availability)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    dentist_id = current_user.get("id")
    if not ObjectId.is_valid(dentist_id):
        raise HTTPException(status_code=404, detail="Dentist not found")
    result = await db.users.update_one(clinic_scope(current_user, {"_id": ObjectId(dentist_id), "role": "dentist"}),
                                       {"$set": {"availability": data.availability}})
    if not result.matched_count:
        raise HTTPException(status_code=404, detail="Dentist not found")
    return {"success": True, "data": {"availability": data.availability}}


@router.get("/dentists", status_code=status.HTTP_200_OK)
async def list_dentists(
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    return await appointment_service.get_dentists(db, current_user, page=page, limit=limit)


@router.get("", status_code=status.HTTP_200_OK)
@router.get("/", status_code=status.HTTP_200_OK, include_in_schema=False)
async def list_appointments(
    startDate: Optional[str] = Query(None),
    endDate: Optional[str] = Query(None),
    dentist: Optional[str] = Query(None),
    patient: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    return await appointment_service.get_appointments(
        db=db,
        user=current_user,
        start_date=startDate,
        end_date=endDate,
        dentist_id=dentist,
        patient_id=patient,
        status_filter=status,
        page=page,
        limit=limit,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
@router.post("/", status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_appointment(
    data: AppointmentCreateSchema,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    if current_user.get("role") == "patient":
        linked_patient = await get_linked_patient(db, current_user)
        if not linked_patient or not is_same_record_id(data.patientId, linked_patient.get("_id")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient record not found")
        data = data.model_copy(update={"patientId": str(linked_patient["_id"])})
    elif current_user.get("role") not in {"administrator", "dentist", "receptionist"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to book appointments")
    ip_address = request.client.host if request.client else None
    return await appointment_service.create_appointment(db, data, current_user, ip_address)


@router.get("/{appointment_id}", status_code=status.HTTP_200_OK)
async def get_appointment(
    appointment_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    return await appointment_service.get_appointment_by_id(db, appointment_id, current_user)


@router.put("/{appointment_id}", status_code=status.HTTP_200_OK)
async def update_appointment(
    appointment_id: str,
    data: AppointmentUpdateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await appointment_service.update_appointment(db, appointment_id, data, current_user, ip_address)


@router.put("/{appointment_id}/reschedule", status_code=status.HTTP_200_OK)
async def reschedule_own_appointment(appointment_id: str, data: RescheduleInput, request: Request,
                                     current_user: dict = Depends(require_roles("patient")), db: AsyncDatabase = Depends(get_database)):
    linked_patient = await get_linked_patient(db, current_user)
    if not linked_patient:
        raise HTTPException(status_code=404, detail="Patient record not found")
    if not ObjectId.is_valid(appointment_id):
        raise HTTPException(status_code=404, detail="Appointment not found")
    appointment = await db.appointments.find_one(clinic_scope(current_user, {"_id": ObjectId(appointment_id)}))
    if not appointment or not is_same_record_id(appointment.get("patient") or appointment.get("patientId"), linked_patient.get("_id")):
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.get("status") not in {"scheduled", "confirmed"}:
        raise HTTPException(status_code=400, detail="This appointment can no longer be rescheduled")
    update = AppointmentUpdateSchema(dentistId=data.dentistId, date=data.date, startTime=data.startTime, duration=data.duration)
    ip_address = request.client.host if request.client else None
    return await appointment_service.update_appointment(db, appointment_id, update, current_user, ip_address)


@router.put("/{appointment_id}/check-in", status_code=status.HTTP_200_OK)
async def set_check_in(appointment_id: str, data: CheckInInput, request: Request,
                       current_user: dict = Depends(require_roles("administrator", "receptionist")),
                       db: AsyncDatabase = Depends(get_database)):
    if not ObjectId.is_valid(appointment_id):
        raise HTTPException(status_code=404, detail="Appointment not found")
    now = datetime.now(timezone.utc)
    fields = {"checkInStatus": data.status, "updatedAt": now, "checkedInAt": now if data.status == "checked-in" else None,
              "checkedInBy": current_user.get("id") if data.status == "checked-in" else None}
    updated = await db.appointments.find_one_and_update(clinic_scope(current_user, {"_id": ObjectId(appointment_id), "status": {"$in": ["scheduled", "confirmed", "in-progress"]}}),
                                                         {"$set": fields}, return_document=True)
    if not updated:
        raise HTTPException(status_code=404, detail="Appointment not found")
    from app.services.audit_service import log_audit_event
    await log_audit_event(db=db, action="CHECK_IN_APPOINTMENT", entity="Appointment", entity_id=appointment_id,
                          user=current_user, details={"checkInStatus": data.status}, ip_address=request.client.host if request.client else None)
    from app.schemas.base import serialize_doc
    return {"success": True, "data": serialize_doc(updated)}


@router.put("/{appointment_id}/status", status_code=status.HTTP_200_OK)
@router.patch("/{appointment_id}/status", status_code=status.HTTP_200_OK, include_in_schema=False)
async def update_status(
    appointment_id: str,
    data: AppointmentStatusUpdateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await appointment_service.update_appointment_status(db, appointment_id, data, current_user, ip_address)


@router.put("/{appointment_id}/cancel", status_code=status.HTTP_200_OK)
async def cancel_patient_appointment(
    appointment_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database),
):
    if current_user.get("role") != "patient":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This cancellation route is for patient accounts")
    appointment_response = await appointment_service.get_appointment_by_id(db, appointment_id, current_user)
    appointment = appointment_response.get("data", {})
    if appointment.get("status") not in {"scheduled", "confirmed"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This appointment can no longer be cancelled")
    ip_address = request.client.host if request.client else None
    return await appointment_service.update_appointment_status(
        db, appointment_id, AppointmentStatusUpdateSchema(status="cancelled"), current_user, ip_address
    )


@router.delete("/{appointment_id}", status_code=status.HTTP_200_OK)
async def delete_appointment(
    appointment_id: str,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await appointment_service.delete_appointment(db, appointment_id, current_user, ip_address)
