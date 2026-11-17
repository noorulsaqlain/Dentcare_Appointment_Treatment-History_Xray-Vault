from typing import Optional, List, Literal
from pydantic import EmailStr, Field
from app.schemas.base import MongoBaseSchema, SafeInputModel


class AddressSchema(SafeInputModel):
    street: Optional[str] = Field("", max_length=200)
    city: Optional[str] = Field("", max_length=100)
    state: Optional[str] = Field("", max_length=100)
    zipCode: Optional[str] = Field("", max_length=20)


class EmergencyContactSchema(SafeInputModel):
    name: Optional[str] = Field("", max_length=100)
    relationship: Optional[str] = Field("", max_length=60)
    phone: Optional[str] = Field("", max_length=32)


class MedicalHistorySchema(SafeInputModel):
    allergies: List[str] = Field(default_factory=list, max_length=50)
    medications: List[str] = Field(default_factory=list, max_length=100)
    chronicConditions: List[str] = Field(default_factory=list, max_length=50)
    bloodGroup: Optional[str] = Field("", max_length=4)
    notes: Optional[str] = Field("", max_length=10000)


class PatientCreateSchema(SafeInputModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    phone: str = Field(..., min_length=5, max_length=32)
    dateOfBirth: str = Field(..., min_length=8, max_length=32)
    gender: Literal["male", "female", "other"]
    address: Optional[AddressSchema] = Field(default_factory=AddressSchema)
    emergencyContact: Optional[EmergencyContactSchema] = Field(default_factory=EmergencyContactSchema)
    medicalHistory: Optional[MedicalHistorySchema] = Field(default_factory=MedicalHistorySchema)
    assignedDentist: Optional[str] = Field(None, max_length=64)
    status: Literal["active", "inactive", "archived"] = "active"


class PatientUpdateSchema(SafeInputModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, min_length=5, max_length=32)
    dateOfBirth: Optional[str] = Field(None, min_length=8, max_length=32)
    gender: Optional[Literal["male", "female", "other"]] = None
    address: Optional[AddressSchema] = None
    emergencyContact: Optional[EmergencyContactSchema] = None
    medicalHistory: Optional[MedicalHistorySchema] = None
    assignedDentist: Optional[str] = Field(None, max_length=64)
    status: Optional[Literal["active", "inactive", "archived"]] = None
