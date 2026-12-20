from typing import Optional

from pydantic import BaseModel, Field


class NotificationSchema(BaseModel):
    id: Optional[str] = None
    userId: str = Field(min_length=1, max_length=128)
    clinicId: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=160)
    message: str = Field(min_length=1, max_length=2000)
    type: str = Field(default="info", max_length=40)
    read: bool = False
