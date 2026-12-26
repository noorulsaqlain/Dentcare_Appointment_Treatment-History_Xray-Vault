from typing import Generic, TypeVar

from pydantic import BaseModel, Field


T = TypeVar("T")


class APIErrorSchema(BaseModel):
    detail: str
    code: str


class PaginationSchema(BaseModel):
    page: int = Field(ge=1)
    limit: int = Field(ge=1)
    total: int = Field(ge=0)
    totalPages: int = Field(ge=0)


class PaginatedResponseSchema(BaseModel, Generic[T]):
    success: bool = True
    count: int = Field(ge=0)
    pagination: PaginationSchema
    data: list[T]


class SignedFileURLSchema(BaseModel):
    url: str
    expiresAt: str
    expiresIn: int = Field(gt=0, le=300)
