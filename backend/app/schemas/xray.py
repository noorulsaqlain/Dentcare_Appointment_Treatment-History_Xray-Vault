from datetime import date
from typing import Literal, Optional

from pydantic import Field, field_validator

from app.schemas.base import SafeInputModel


class XRayUploadMetadataSchema(SafeInputModel):
    patientId: str = Field(min_length=24, max_length=64)
    type: Literal["periapical", "bitewing", "panoramic", "cephalometric", "cbct", "other"] = "bitewing"
    takenDate: Optional[str] = Field(default=None, max_length=10)
    notes: str = Field(default="", max_length=2000)
    findings: str = Field(default="", max_length=5000)
    teethNumbers: Optional[str] = Field(default=None, max_length=100)

    @field_validator("takenDate")
    @classmethod
    def validate_taken_date(cls, value: Optional[str]) -> Optional[str]:
        if value:
            date.fromisoformat(value)
        return value
