from typing import Optional, List, Union
from pydantic import BaseModel, Field


class SymptomAnalysisRequest(BaseModel):
    symptoms: str = Field(..., min_length=3)
    patientHistory: Optional[Union[str, List[str]]] = None
    currentMedications: Optional[Union[str, List[str]]] = None


class TreatmentSuggestionRequest(BaseModel):
    condition: str = Field(..., min_length=2)
    severity: Optional[str] = "moderate"
    patientAge: Optional[int] = None
