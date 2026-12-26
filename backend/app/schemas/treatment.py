from typing import Optional, List, Literal
from pydantic import Field
from app.schemas.base import SafeInputModel


class ToothSchema(SafeInputModel):
    toothNumber: int = Field(..., ge=1, le=32)
    condition: Optional[str] = Field("", max_length=80)
    surface: Optional[str] = Field("", max_length=40)


class ProcedureSchema(SafeInputModel):
    code: Optional[str] = Field("", max_length=40)
    description: Optional[str] = Field("", max_length=240)
    notes: Optional[str] = Field("", max_length=2000)


class PrescriptionSchema(SafeInputModel):
    medication: str = Field(..., min_length=1, max_length=120)
    dosage: str = Field(..., min_length=1, max_length=80)
    frequency: str = Field(..., min_length=1, max_length=80)
    duration: str = Field(..., min_length=1, max_length=80)
    instructions: Optional[str] = Field("", max_length=1000)


class TreatmentCreateSchema(SafeInputModel):
    patientId: str = Field(..., min_length=24, max_length=64)
    dentistId: Optional[str] = Field(None, max_length=64)
    appointmentId: Optional[str] = Field(None, max_length=64)
    treatmentType: str = Field(..., min_length=1, max_length=100)
    diagnosis: str = Field(..., min_length=1, max_length=5000)
    teeth: List[ToothSchema] = Field(default_factory=list, max_length=32)
    procedure: Optional[ProcedureSchema] = Field(default_factory=ProcedureSchema)
    prescriptions: List[PrescriptionSchema] = Field(default_factory=list, max_length=50)
    status: Literal["planned", "in-progress", "completed"] = "planned"
    notes: Optional[str] = Field("", max_length=5000)


class TreatmentUpdateSchema(SafeInputModel):
    treatmentType: Optional[str] = Field(None, min_length=1, max_length=100)
    diagnosis: Optional[str] = Field(None, min_length=1, max_length=5000)
    teeth: Optional[List[ToothSchema]] = Field(None, max_length=32)
    procedure: Optional[ProcedureSchema] = None
    prescriptions: Optional[List[PrescriptionSchema]] = Field(None, max_length=50)
    status: Optional[Literal["planned", "in-progress", "completed"]] = None
    notes: Optional[str] = Field(None, max_length=5000)
