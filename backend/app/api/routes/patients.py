from typing import Optional
from fastapi import APIRouter, Depends, Request, status, Query, HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import get_current_user, require_roles
from app.schemas.patient import PatientCreateSchema, PatientUpdateSchema, MedicalHistorySchema, EmergencyContactSchema
from app.services import patient_service
from app.services.record_access import get_linked_patient
from app.schemas.base import serialize_doc

router = APIRouter(prefix="/patients", tags=["Patients"])

PATIENT_PORTAL_FIELDS = {"_id", "id", "name", "firstName", "lastName", "patientNumber", "phone", "email",
                         "dateOfBirth", "gender", "address", "emergencyContact", "allergies", "medications",
                         "chronicConditions", "bloodGroup", "medicalHistory", "createdAt", "updatedAt"}


def patient_portal_record(record: dict) -> dict:
    return {key: value for key, value in record.items() if key in PATIENT_PORTAL_FIELDS}


@router.get("/me", status_code=status.HTTP_200_OK)
async def get_my_patient_record(current_user: dict = Depends(require_roles("patient")), db: AsyncDatabase = Depends(get_database)):
    patient = await get_linked_patient(db, current_user)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient record not found")
    return {"success": True, "data": patient_portal_record(serialize_doc(patient))}


@router.put("/me/medical-history", status_code=status.HTTP_200_OK)
async def update_my_medical_history(data: MedicalHistorySchema, request: Request,
                                    current_user: dict = Depends(require_roles("patient")), db: AsyncDatabase = Depends(get_database)):
    patient = await get_linked_patient(db, current_user)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient record not found")
    response = await patient_service.update_medical_history(db, str(patient["_id"]), data, current_user,
                                                             request.client.host if request.client else None)
    response["data"] = patient_portal_record(response["data"])
    return response


@router.put("/me/emergency-contact", status_code=status.HTTP_200_OK)
async def update_my_emergency_contact(
    data: EmergencyContactSchema, request: Request,
    current_user: dict = Depends(require_roles("patient")), db: AsyncDatabase = Depends(get_database),
):
    patient = await get_linked_patient(db, current_user)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient record not found")
    response = await patient_service.update_emergency_contact(
        db, str(patient["_id"]), data, current_user, request.client.host if request.client else None
    )
    response["data"] = patient_portal_record(response["data"])
    return response


@router.get("", status_code=status.HTTP_200_OK)
@router.get("/", status_code=status.HTTP_200_OK, include_in_schema=False)
async def list_patients(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    sort: str = Query("createdAt"),
    order: str = Query("desc"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    sort_order = -1 if order == "desc" else 1
    return await patient_service.get_patients(
        db=db,
        user=current_user,
        search=search,
        status_filter=status,
        sort_by=sort,
        sort_order=sort_order,
        page=page,
        limit=limit
    )


@router.post("", status_code=status.HTTP_201_CREATED)
@router.post("/", status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_patient(
    data: PatientCreateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await patient_service.create_patient(db, data, current_user, ip_address)


@router.get("/{patient_id}", status_code=status.HTTP_200_OK)
async def get_patient(
    patient_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    return await patient_service.get_patient_by_id(db, patient_id, current_user)


@router.get("/{patient_id}/history", status_code=status.HTTP_200_OK)
async def get_patient_history_route(
    patient_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    return await patient_service.get_patient_history(db, patient_id, current_user, page=page, limit=limit)


@router.put("/{patient_id}", status_code=status.HTTP_200_OK)
async def update_patient(
    patient_id: str,
    data: PatientUpdateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "dentist", "receptionist")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await patient_service.update_patient(db, patient_id, data, current_user, ip_address)


@router.delete("/{patient_id}", status_code=status.HTTP_200_OK)
async def delete_patient(
    patient_id: str,
    request: Request,
    current_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await patient_service.delete_patient(db, patient_id, current_user, ip_address)


@router.put("/{patient_id}/medical-history", status_code=status.HTTP_200_OK)
async def update_patient_medical_history(
    patient_id: str,
    data: MedicalHistorySchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await patient_service.update_medical_history(db, patient_id, data, current_user, ip_address)
