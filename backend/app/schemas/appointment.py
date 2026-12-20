from typing import Optional, Literal
from pydantic import Field
from app.schemas.base import SafeInputModel

AppointmentType = Literal[
    "checkup", "cleaning", "filling", "root-canal", 
    "extraction", "whitening", "orthodontics", "other"
]

AppointmentStatus = Literal[
    "scheduled", "confirmed", "in-progress", "completed", "cancelled", "no-show"
]


class AppointmentCreateSchema(SafeInputModel):
    patientId: str = Field(..., min_length=24, max_length=64)
    dentistId: Optional[str] = Field(None, max_length=64)
    date: str = Field(..., min_length=8, max_length=32)
    startTime: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    endTime: Optional[str] = Field(None, pattern=r"^\d{2}:\d{2}$")
    duration: int = Field(default=30, ge=5, le=480)
    type: AppointmentType = "checkup"
    serviceId: Optional[str] = Field(None, max_length=64)
    notes: Optional[str] = Field("", max_length=2000)


class AppointmentUpdateSchema(SafeInputModel):
    dentistId: Optional[str] = Field(None, max_length=64)
    date: Optional[str] = Field(None, min_length=8, max_length=32)
    startTime: Optional[str] = Field(None, pattern=r"^\d{2}:\d{2}$")
    endTime: Optional[str] = Field(None, pattern=r"^\d{2}:\d{2}$")
    duration: Optional[int] = Field(None, ge=5, le=480)
    type: Optional[AppointmentType] = None
    serviceId: Optional[str] = Field(None, max_length=64)
    status: Optional[AppointmentStatus] = None
    notes: Optional[str] = Field(None, max_length=2000)
    cancellationReason: Optional[str] = Field(None, max_length=500)


class AppointmentStatusUpdateSchema(SafeInputModel):
    status: AppointmentStatus
    cancellationReason: Optional[str] = Field(None, max_length=500)
