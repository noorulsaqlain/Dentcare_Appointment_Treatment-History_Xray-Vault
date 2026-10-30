from fastapi import APIRouter, Depends, Request, status
from pymongo.asynchronous.database import AsyncDatabase
from app.database.connection import get_database
from app.api.deps import get_current_user, require_roles
from app.schemas.treatment import TreatmentCreateSchema, TreatmentUpdateSchema
from app.services import treatment_service

router = APIRouter(prefix="/treatments", tags=["Treatments"])


@router.get("/patient/{patient_id}", status_code=status.HTTP_200_OK)
async def get_patient_treatments(
    patient_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_database)
):
    return await treatment_service.get_patient_treatments(db, patient_id, current_user)


@router.post("", status_code=status.HTTP_201_CREATED)
@router.post("/", status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_treatment(
    data: TreatmentCreateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("admin", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await treatment_service.create_treatment(db, data, current_user, ip_address)


@router.put("/{treatment_id}", status_code=status.HTTP_200_OK)
async def update_treatment(
    treatment_id: str,
    data: TreatmentUpdateSchema,
    request: Request,
    current_user: dict = Depends(require_roles("admin", "dentist")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await treatment_service.update_treatment(db, treatment_id, data, current_user, ip_address)


@router.delete("/{treatment_id}", status_code=status.HTTP_200_OK)
async def delete_treatment(
    treatment_id: str,
    request: Request,
    current_user: dict = Depends(require_roles("admin")),
    db: AsyncDatabase = Depends(get_database)
):
    ip_address = request.client.host if request.client else None
    return await treatment_service.delete_treatment(db, treatment_id, current_user, ip_address)
