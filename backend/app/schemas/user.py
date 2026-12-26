from typing import Optional, Literal
from pydantic import BaseModel, EmailStr, Field
from app.schemas.base import MongoBaseSchema, SafeInputModel


# Option A Role Definitions
UserRole = Literal["administrator", "dentist", "receptionist", "patient"]


class UserRegisterSchema(SafeInputModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    role: Literal["patient"] = "patient"
    phone: Optional[str] = Field(None, max_length=32)


class UpdateDetailsSchema(SafeInputModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=32)
    specialization: Optional[str] = Field(None, max_length=120)


class UserAdminCreateSchema(SafeInputModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    role: UserRole = "patient"
    phone: Optional[str] = Field(None, max_length=32)
    specialization: Optional[str] = Field(None, max_length=120)
    clinicId: Optional[str] = Field(None, max_length=64)
    isActive: bool = True
    status: str = "active"


class UserAdminUpdateSchema(SafeInputModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=32)
    specialization: Optional[str] = Field(None, max_length=120)
    isActive: Optional[bool] = None
    status: Optional[str] = None
    clinicId: Optional[str] = Field(None, max_length=64)


class UserResponseData(MongoBaseSchema):
    id: str
    clerkId: Optional[str] = None
    name: str
    email: str
    role: str
    phone: Optional[str] = None
    specialization: Optional[str] = None
    avatar: Optional[str] = "default-avatar.png"
    clinicId: Optional[str] = None
    isActive: bool = True
    status: Optional[str] = "active"
