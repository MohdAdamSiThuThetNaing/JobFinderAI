from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

EmploymentType = Literal["full_time", "part_time", "contract", "internship"]


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    company: str
    description: str
    location: str
    employment_type: EmploymentType
    salary_min: Decimal | None
    salary_max: Decimal | None
    is_remote: bool
    posted_at: datetime


class JobPage(BaseModel):
    items: list[JobOut]
    page: int
    page_size: int
    total: int


class JobCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=2, max_length=180)
    company: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=10)
    location: str = Field(min_length=2, max_length=160)
    employment_type: EmploymentType
    salary_min: Decimal | None = Field(default=None, ge=0)
    salary_max: Decimal | None = Field(default=None, ge=0)
    is_remote: bool = False

    @model_validator(mode="after")
    def validate_salary_range(self) -> "JobCreate":
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_min > self.salary_max
        ):
            raise ValueError("salary_min cannot exceed salary_max")
        return self


class JobUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=2, max_length=180)
    company: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, min_length=10)
    location: str | None = Field(default=None, min_length=2, max_length=160)
    employment_type: EmploymentType | None = None
    salary_min: Decimal | None = Field(default=None, ge=0)
    salary_max: Decimal | None = Field(default=None, ge=0)
    is_remote: bool | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_salary_range(self) -> "JobUpdate":
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_min > self.salary_max
        ):
            raise ValueError("salary_min cannot exceed salary_max")
        return self


class JobSearchFilters(BaseModel):
    q: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=160)
    employment_type: EmploymentType | None = None
    remote: bool | None = None
    min_salary: Decimal | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_salary(self) -> "JobSearchFilters":
        if self.min_salary is not None and not self.min_salary.is_finite():
            raise ValueError("min_salary must be finite")
        return self
