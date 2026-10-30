from typing import Optional, Literal
from pydantic import BaseModel, EmailStr, Field
from app.schemas.base import MongoBaseSchema


UserRole = Literal["admin", "dentist", "receptionist", "assistant"]


class UserRegisterSchema(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: UserRole = "receptionist"
    phone: Optional[str] = None
    specialization: Optional[str] = None
    clinicId: Optional[str] = None


class UserLoginSchema(BaseModel):
    email: EmailStr
    password: str


class UpdateDetailsSchema(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    specialization: Optional[str] = None


class UpdatePasswordSchema(BaseModel):
    currentPassword: str
    newPassword: str = Field(..., min_length=6)


class UserAdminCreateSchema(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: UserRole = "receptionist"
    phone: Optional[str] = None
    specialization: Optional[str] = None
    clinicId: Optional[str] = None
    isActive: bool = True


class UserAdminUpdateSchema(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[UserRole] = None
    phone: Optional[str] = None
    specialization: Optional[str] = None
    isActive: Optional[bool] = None
    clinicId: Optional[str] = None


class UserResponseData(MongoBaseSchema):
    id: str
    name: str
    email: str
    role: str
    phone: Optional[str] = None
    specialization: Optional[str] = None
    avatar: Optional[str] = "default-avatar.png"
    clinicId: Optional[str] = None
    isActive: bool = True
