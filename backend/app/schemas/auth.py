from typing import Optional, Dict, Any
from pydantic import BaseModel, EmailStr
from app.schemas.user import UserResponseData


class UserSyncRequest(BaseModel):
    """Optional payload sent by frontend on initial sync if client already has profile data."""
    email: Optional[EmailStr] = None
    name: Optional[str] = None
    avatar: Optional[str] = None


class AuthMeResponse(BaseModel):
    success: bool = True
    data: UserResponseData


class UserSyncResponse(BaseModel):
    success: bool = True
    message: str
    user: UserResponseData

