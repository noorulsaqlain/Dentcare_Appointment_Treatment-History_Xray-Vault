from typing import Optional
from fastapi import APIRouter, Depends, Request, status, Query, HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import get_current_user, require_roles
from app.schemas.appointment import AppointmentCreateSchema, AppointmentUpdateSchema, AppointmentStatusUpdateSchema
from app.services import appointment_service
from app.services.record_access import get_linked_patient, is_same_record_id

router = APIRouter(prefix="/appointments", tags=["Appointments"])


@router.get("/dentists", status_code=status.HTTP_200_OK)
async def list_dentists(
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    return await appointment_service.get_dentists(db, current_user)


@router.get("", status_code=status.HTTP_200_OK)
@router.get("/", status_code=status.HTTP_200_OK, include_in_schema=False)
async def list_appointments(
    startDate: Optional[str] = Query(None),
    endDate: Optional[str] = Query(None),
    dentist: Optional[str] = Query(None),
    patient: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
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
        status_filter=status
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
