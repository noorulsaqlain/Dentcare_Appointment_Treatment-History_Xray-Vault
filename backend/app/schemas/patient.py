from typing import Optional, List, Literal
from pydantic import BaseModel, Field
from datetime import datetime
from app.schemas.base import MongoBaseSchema


class AddressSchema(BaseModel):
    street: Optional[str] = ""
    city: Optional[str] = ""
    state: Optional[str] = ""
    zipCode: Optional[str] = ""


class EmergencyContactSchema(BaseModel):
    name: Optional[str] = ""
    relationship: Optional[str] = ""
    phone: Optional[str] = ""


class MedicalHistorySchema(BaseModel):
    allergies: List[str] = Field(default_factory=list)
    medications: List[str] = Field(default_factory=list)
    chronicConditions: List[str] = Field(default_factory=list)
    bloodGroup: Optional[str] = ""
    notes: Optional[str] = ""


class PatientCreateSchema(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: Optional[str] = None
    phone: str = Field(..., min_length=5)
    dateOfBirth: str
    gender: Literal["male", "female", "other"]
    address: Optional[AddressSchema] = Field(default_factory=AddressSchema)
    emergencyContact: Optional[EmergencyContactSchema] = Field(default_factory=EmergencyContactSchema)
    medicalHistory: Optional[MedicalHistorySchema] = Field(default_factory=MedicalHistorySchema)
    assignedDentist: Optional[str] = None
    status: Literal["active", "inactive", "archived"] = "active"


class PatientUpdateSchema(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    dateOfBirth: Optional[str] = None
    gender: Optional[Literal["male", "female", "other"]] = None
    address: Optional[AddressSchema] = None
    emergencyContact: Optional[EmergencyContactSchema] = None
    medicalHistory: Optional[MedicalHistorySchema] = None
    assignedDentist: Optional[str] = None
    status: Optional[Literal["active", "inactive", "archived"]] = None
