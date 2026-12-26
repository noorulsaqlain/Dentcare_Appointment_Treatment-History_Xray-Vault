from typing import Optional

from pydantic import BaseModel, Field


class ServiceSchema(BaseModel):
    id: Optional[str] = None
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=2000)
    durationMinutes: int = Field(default=30, ge=5, le=480)
    price: float = Field(ge=0, le=10000000)
    isActive: bool = True
    clinicId: str = Field(min_length=1, max_length=64)
