from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.jobs import JobOut


class ResumeAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    headline: str | None = Field(default=None, max_length=160)
    skills: list[str] = Field(max_length=60)
    experience_years: Decimal | None = Field(default=None, ge=0, le=80)
    experience_summary: str = Field(min_length=1, max_length=5000)


class ResumeAnalysisResponse(ResumeAnalysis):
    message: str = "Resume analyzed. Review the extracted profile details."


class JobMatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    score: int = Field(ge=0, le=100)
    explanation: str = Field(min_length=1, max_length=1200)
    matching_skills: list[str] = Field(max_length=30)
    missing_skills: list[str] = Field(max_length=30)


class JobMatchResponse(BaseModel):
    job: JobOut
    score: int = Field(ge=0, le=100)
    explanation: str
    matching_skills: list[str]
    missing_skills: list[str]


class JobRecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recommendations: list[JobMatchRequest] = Field(max_length=20)


class JobRecommendation(BaseModel):
    job: JobOut
    score: int = Field(ge=0, le=100)
    explanation: str
    matching_skills: list[str]
    missing_skills: list[str]


class JobRecommendationsResponse(BaseModel):
    recommendations: list[JobRecommendation]


class CoverLetterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tone: str = Field(default="professional", pattern="^(professional|warm|confident)$")
    additional_context: str | None = Field(default=None, max_length=2000)


class CoverLetterResponse(BaseModel):
    cover_letter: str = Field(min_length=1, max_length=8000)
