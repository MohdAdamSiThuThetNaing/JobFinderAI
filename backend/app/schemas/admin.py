from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.jobs import JobOut


class AdminJobOut(JobOut):
    is_active: bool


class AdminJobPage(BaseModel):
    items: list[AdminJobOut]
    page: int
    page_size: int
    total: int


class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    headline: str | None
    location: str | None
    is_admin: bool
    is_active: bool
    created_at: datetime


class AdminUserPage(BaseModel):
    items: list[AdminUserOut]
    page: int
    page_size: int
    total: int


class UserStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool
