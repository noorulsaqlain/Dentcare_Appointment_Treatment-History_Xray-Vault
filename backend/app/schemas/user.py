from typing import Optional, Literal
from pydantic import BaseModel, EmailStr, Field
from app.schemas.base import MongoBaseSchema


# Option A Role Definitions
UserRole = Literal["administrator", "dentist", "receptionist", "patient"]


class UserRegisterSchema(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    role: Literal["patient"] = "patient"
    phone: Optional[str] = None


class UpdateDetailsSchema(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    specialization: Optional[str] = None


class UserAdminCreateSchema(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    role: UserRole = "patient"
    phone: Optional[str] = None
    specialization: Optional[str] = None
    clinicId: Optional[str] = None
    isActive: bool = True
    status: str = "active"


class UserAdminUpdateSchema(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    phone: Optional[str] = None
    specialization: Optional[str] = None
    isActive: Optional[bool] = None
    status: Optional[str] = None
    clinicId: Optional[str] = None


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
