from uuid import UUID

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DatabaseSession
from app.models.job import Job
from app.models.saved_job import SavedJob
from app.schemas.jobs import JobOut

router = APIRouter(prefix="/saved-jobs", tags=["saved jobs"])


@router.get("", response_model=list[JobOut], summary="List saved job listings")
def list_saved_jobs(current_user: CurrentUser, db: DatabaseSession) -> list[Job]:
    return list(
        db.scalars(
            select(Job)
            .join(SavedJob, SavedJob.job_id == Job.id)
            .where(SavedJob.user_id == current_user.id, Job.is_active.is_(True))
            .order_by(SavedJob.saved_at.desc())
        ).all()
    )


@router.put(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Save a job listing",
)
def save_job(job_id: UUID, current_user: CurrentUser, db: DatabaseSession) -> Response:
    job = db.get(Job, job_id)
    if job is None or not job.is_active:
        raise HTTPException(status_code=404, detail="Job listing not found")
    if db.get(SavedJob, (current_user.id, job_id)) is None:
        db.add(SavedJob(user_id=current_user.id, job_id=job_id))
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a saved job",
)
def unsave_job(job_id: UUID, current_user: CurrentUser, db: DatabaseSession) -> Response:
    saved_job = db.get(SavedJob, (current_user.id, job_id))
    if saved_job is not None:
        db.delete(saved_job)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
