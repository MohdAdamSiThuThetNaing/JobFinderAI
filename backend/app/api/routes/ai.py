from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select

from app.ai.resume_parser import extract_resume_text
from app.ai.schemas import (
    CoverLetterRequest,
    CoverLetterResponse,
    JobMatchResponse,
    JobRecommendation,
    JobRecommendationsResponse,
    ResumeAnalysisResponse,
)
from app.ai.service import AIService, AIServiceError, get_ai_service
from app.api.deps import CurrentUser, DatabaseSession
from app.models.job import Job
from app.models.user import User

router = APIRouter(prefix="/ai", tags=["AI career tools"])
AIServiceDependency = Annotated[AIService, Depends(get_ai_service)]
MAX_RECOMMENDATION_CANDIDATES = 25


@router.post(
    "/resume/analyze",
    response_model=ResumeAnalysisResponse,
    summary="Analyze a resume and extract candidate skills and experience",
    description=(
        "Accepts a PDF, DOCX, or TXT resume up to 5 MB. Extracted profile data is saved; "
        "the uploaded document itself is not stored. Resume text is sent to the configured "
        "server-side LLM provider for analysis."
    ),
)
async def analyze_resume(
    current_user: CurrentUser,
    db: DatabaseSession,
    ai_service: AIServiceDependency,
    file: Annotated[UploadFile, File(description="PDF, DOCX, or TXT resume; maximum 5 MB")],
) -> ResumeAnalysisResponse:
    resume_text = await extract_resume_text(file)
    try:
        analysis = await ai_service.analyze_resume(resume_text)
    except AIServiceError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from error

    current_user.headline = analysis.headline or current_user.headline
    current_user.skills = ", ".join(analysis.skills)
    current_user.experience_years = (
        float(analysis.experience_years) if analysis.experience_years is not None else None
    )
    current_user.experience_summary = analysis.experience_summary
    db.commit()
    db.refresh(current_user)

    return ResumeAnalysisResponse(
        headline=analysis.headline,
        skills=analysis.skills,
        experience_years=analysis.experience_years,
        experience_summary=analysis.experience_summary,
    )


@router.get(
    "/jobs/recommendations",
    response_model=JobRecommendationsResponse,
    summary="Recommend available jobs using the candidate profile",
)
async def recommend_jobs(
    current_user: CurrentUser,
    db: DatabaseSession,
    ai_service: AIServiceDependency,
    limit: Annotated[int, Query(ge=1, le=MAX_RECOMMENDATION_CANDIDATES)] = 15,
) -> JobRecommendationsResponse:
    _require_candidate_profile(current_user)
    jobs = list(
        db.scalars(
            select(Job)
            .where(Job.is_active.is_(True))
            .order_by(Job.posted_at.desc(), Job.id)
            .limit(limit)
        ).all()
    )
    if not jobs:
        return JobRecommendationsResponse(recommendations=[])

    try:
        matches = await ai_service.recommend_jobs(current_user, jobs)
    except AIServiceError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from error

    jobs_by_id = {job.id: job for job in jobs}
    return JobRecommendationsResponse(
        recommendations=[
            JobRecommendation(
                job=jobs_by_id[match.job_id],
                score=match.score,
                explanation=match.explanation,
                matching_skills=match.matching_skills,
                missing_skills=match.missing_skills,
            )
            for match in matches
        ]
    )


@router.get(
    "/jobs/{job_id}/match",
    response_model=JobMatchResponse,
    summary="Explain how a job matches the candidate",
)
async def explain_job_match(
    job_id: UUID,
    current_user: CurrentUser,
    db: DatabaseSession,
    ai_service: AIServiceDependency,
) -> JobMatchResponse:
    _require_candidate_profile(current_user)
    job = db.get(Job, job_id)
    if job is None or not job.is_active:
        raise HTTPException(status_code=404, detail="Job listing not found")
    try:
        match = await ai_service.match_job(current_user, job)
    except AIServiceError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from error
    return JobMatchResponse(
        job=job,
        score=match.score,
        explanation=match.explanation,
        matching_skills=match.matching_skills,
        missing_skills=match.missing_skills,
    )


@router.post(
    "/jobs/{job_id}/cover-letter",
    response_model=CoverLetterResponse,
    summary="Generate a tailored cover letter for a job",
)
async def generate_cover_letter(
    job_id: UUID,
    payload: CoverLetterRequest,
    current_user: CurrentUser,
    db: DatabaseSession,
    ai_service: AIServiceDependency,
) -> CoverLetterResponse:
    _require_candidate_profile(current_user)
    job = db.get(Job, job_id)
    if job is None or not job.is_active:
        raise HTTPException(status_code=404, detail="Job listing not found")
    try:
        return await ai_service.generate_cover_letter(
            current_user,
            job,
            payload.tone,
            payload.additional_context,
        )
    except AIServiceError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from error


def _require_candidate_profile(user: User) -> None:
    if not user.skills and not user.experience_summary and not user.headline:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Analyze a resume or add profile skills before using job matching",
        )
