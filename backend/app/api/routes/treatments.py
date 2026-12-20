from typing import Optional
from fastapi import APIRouter, Depends, Request, status, Query
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import require_roles
from app.schemas.treatment import TreatmentCreateSchema, TreatmentUpdateSchema
from app.services import treatment_service

router = APIRouter(prefix="/treatments", tags=["Treatments"])


@router.get("", status_code=status.HTTP_200_OK)
@router.get("/", status_code=status.HTTP_200_OK, include_in_schema=False)
async def list_treatments(
    patient: Optional[str] = Query(None),
    dentist: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    current_user: dict = Depends(require_roles("administrator", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    return await treatment_service.get_treatments(
        db=db,
        user=current_user,
        patient_id=patient,
        dentist_id=dentist,
        status_filter=status,
        page=page,
        limit=limit
    )


@router.get("/patient/{patient_id}", status_code=status.HTTP_200_OK)
async def get_patient_treatments(
    patient_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(require_roles("administrator", "dentist", "patient")),
    db: AsyncDatabase = Depends(get_database)
):
    return await treatment_service.get_patient_treatments(db, patient_id, current_user, page=page, limit=limit)


@router.get("/{treatment_id}", status_code=status.HTTP_200_OK)
async def get_treatment(
    treatment_id: str,
    current_user: dict = Depends(require_roles("administrator", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    return await treatment_service.get_treatment_by_id(db, treatment_id, current_user)


@router.post("", status_code=status.HTTP_201_CREATED)
@router.post("/", status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_treatment(
    data: TreatmentCreateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await treatment_service.create_treatment(db, data, current_user, ip_address)


@router.put("/{treatment_id}", status_code=status.HTTP_200_OK)
async def update_treatment(
    treatment_id: str,
    data: TreatmentUpdateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("administrator", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await treatment_service.update_treatment(db, treatment_id, data, current_user, ip_address)


@router.delete("/{treatment_id}", status_code=status.HTTP_200_OK)
async def delete_treatment(
    treatment_id: str,
    request: Request,
    current_user: dict = Depends(require_roles("administrator")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await treatment_service.delete_treatment(db, treatment_id, current_user, ip_address)
