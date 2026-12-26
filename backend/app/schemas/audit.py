from typing import Optional

from pydantic import BaseModel, Field


class AuditLogSchema(BaseModel):
    id: Optional[str] = None
    action: str = Field(min_length=1, max_length=80)
    entity: str = Field(min_length=1, max_length=80)
    entityId: str = Field(min_length=1, max_length=128)
    userId: Optional[str] = None
    userRole: str = Field(min_length=1, max_length=40)
    clinicId: Optional[str] = None
    details: dict = Field(default_factory=dict)
