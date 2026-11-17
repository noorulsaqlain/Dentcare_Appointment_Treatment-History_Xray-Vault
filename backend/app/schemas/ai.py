from typing import Optional, List, Union
from pydantic import Field
from app.schemas.base import SafeInputModel


class SymptomAnalysisRequest(SafeInputModel):
    symptoms: str = Field(..., min_length=1, max_length=4000)
    patientAge: Optional[Union[str, int]] = Field("Adult", ge=0, le=130)
    medicalHistory: Optional[Union[str, List[str]]] = Field(None, max_length=10000)
    patientHistory: Optional[Union[str, List[str]]] = Field(None, max_length=10000)
    currentMedications: Optional[Union[str, List[str]]] = Field(None, max_length=100)
    medications: Optional[Union[str, List[str]]] = Field(None, max_length=100)
    teethNumbers: Optional[Union[str, List[int]]] = Field(None, max_length=32)


class TreatmentSuggestionRequest(SafeInputModel):
    condition: str = Field(..., min_length=2, max_length=1000)
    severity: Optional[str] = Field("moderate", max_length=40)
    patientAge: Optional[int] = Field(None, ge=0, le=130)
