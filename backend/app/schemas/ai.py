from typing import Optional, List, Union
from pydantic import BaseModel, Field


class SymptomAnalysisRequest(BaseModel):
    symptoms: str = Field(..., min_length=1)
    patientAge: Optional[Union[str, int]] = "Adult"
    medicalHistory: Optional[Union[str, List[str]]] = None
    patientHistory: Optional[Union[str, List[str]]] = None
    currentMedications: Optional[Union[str, List[str]]] = None
    medications: Optional[Union[str, List[str]]] = None
    teethNumbers: Optional[Union[str, List[int]]] = None


class TreatmentSuggestionRequest(BaseModel):
    condition: str = Field(..., min_length=2)
    severity: Optional[str] = "moderate"
    patientAge: Optional[int] = None
