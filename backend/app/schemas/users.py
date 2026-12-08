from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str
    headline: str | None
    location: str | None
    bio: str | None
    skills: str | None
    experience_summary: str | None
    experience_years: float | None
    resume_url: str | None
    created_at: datetime


class UserProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    headline: str | None = Field(default=None, max_length=160)
    location: str | None = Field(default=None, max_length=160)
    bio: str | None = Field(default=None, max_length=5000)
    skills: str | None = Field(default=None, max_length=2000)
    experience_summary: str | None = Field(default=None, max_length=5000)
    resume_url: HttpUrl | None = None
