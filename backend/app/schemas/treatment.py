from typing import Optional, List, Literal
from pydantic import BaseModel, Field


class ToothSchema(BaseModel):
    toothNumber: int = Field(..., ge=1, le=32)
    condition: Optional[str] = ""
    surface: Optional[str] = ""


class ProcedureSchema(BaseModel):
    code: Optional[str] = ""
    description: Optional[str] = ""
    notes: Optional[str] = ""


class PrescriptionSchema(BaseModel):
    medication: str
    dosage: str
    frequency: str
    duration: str
    instructions: Optional[str] = ""


class CostSchema(BaseModel):
    treatmentCost: float = 0.0
    discount: float = 0.0
    insuranceCovered: float = 0.0
    finalAmount: float = 0.0
    paymentStatus: Literal["pending", "partial", "paid"] = "pending"


class TreatmentCreateSchema(BaseModel):
    patientId: str
    dentistId: Optional[str] = None
    appointmentId: Optional[str] = None
    treatmentType: str
    diagnosis: str
    teeth: List[ToothSchema] = Field(default_factory=list)
    procedure: Optional[ProcedureSchema] = Field(default_factory=ProcedureSchema)
    prescriptions: List[PrescriptionSchema] = Field(default_factory=list)
    cost: Optional[CostSchema] = Field(default_factory=CostSchema)
    status: Literal["planned", "in-progress", "completed"] = "planned"
    notes: Optional[str] = ""


class TreatmentUpdateSchema(BaseModel):
    treatmentType: Optional[str] = None
    diagnosis: Optional[str] = None
    teeth: Optional[List[ToothSchema]] = None
    procedure: Optional[ProcedureSchema] = None
    prescriptions: Optional[List[PrescriptionSchema]] = None
    cost: Optional[CostSchema] = None
    status: Optional[Literal["planned", "in-progress", "completed"]] = None
    notes: Optional[str] = None
