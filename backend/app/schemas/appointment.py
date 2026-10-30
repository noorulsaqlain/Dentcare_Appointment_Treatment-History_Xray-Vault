from typing import Optional, Literal
from pydantic import BaseModel, Field

AppointmentType = Literal[
    "checkup", "cleaning", "filling", "root-canal", 
    "extraction", "whitening", "orthodontics", "other"
]

AppointmentStatus = Literal[
    "scheduled", "confirmed", "in-progress", "completed", "cancelled", "no-show"
]


class AppointmentCreateSchema(BaseModel):
    patientId: str
    dentistId: Optional[str] = None
    date: str
    startTime: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    endTime: Optional[str] = Field(None, pattern=r"^\d{2}:\d{2}$")
    duration: int = 30
    type: AppointmentType = "checkup"
    notes: Optional[str] = ""


class AppointmentUpdateSchema(BaseModel):
    dentistId: Optional[str] = None
    date: Optional[str] = None
    startTime: Optional[str] = None
    endTime: Optional[str] = None
    duration: Optional[int] = None
    type: Optional[AppointmentType] = None
    status: Optional[AppointmentStatus] = None
    notes: Optional[str] = None
    cancellationReason: Optional[str] = None


class AppointmentStatusUpdateSchema(BaseModel):
    status: AppointmentStatus
    cancellationReason: Optional[str] = None
