from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentAdmin, CurrentUser, DatabaseSession
from app.models.application import Application
from app.models.job import Job
from app.schemas.applications import (
    ApplicationCreate,
    ApplicationOut,
    ApplicationStatusUpdate,
)

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post(
    "/jobs/{job_id}",
    response_model=ApplicationOut,
    status_code=status.HTTP_201_CREATED,
    summary="Apply to a job",
)
def create_application(
    job_id: UUID,
    payload: ApplicationCreate,
    current_user: CurrentUser,
    db: DatabaseSession,
) -> ApplicationOut:
    job = db.get(Job, job_id)
    if job is None or not job.is_active:
        raise HTTPException(status_code=404, detail="Job listing not found")
    existing = db.scalar(
        select(Application).where(
            Application.user_id == current_user.id,
            Application.job_id == job_id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already applied to this job",
        )
    application = Application(
        user_id=current_user.id,
        job_id=job_id,
        cover_letter=payload.cover_letter,
    )
    db.add(application)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already applied to this job",
        ) from None
    db.refresh(application)
    return ApplicationOut(
        id=application.id,
        status=application.status,
        cover_letter=application.cover_letter,
        created_at=application.created_at,
        job=job,
    )


@router.get("", response_model=list[ApplicationOut], summary="Track your applications")
def list_applications(current_user: CurrentUser, db: DatabaseSession) -> list[ApplicationOut]:
    records = db.execute(
        select(Application, Job)
        .join(Job, Application.job_id == Job.id)
        .where(Application.user_id == current_user.id)
        .order_by(Application.created_at.desc())
    ).all()
    return [
        ApplicationOut(
            id=application.id,
            status=application.status,
            cover_letter=application.cover_letter,
            created_at=application.created_at,
            job=job,
        )
        for application, job in records
    ]


@router.patch(
    "/{application_id}/status",
    response_model=ApplicationOut,
    summary="Update an application status (administrator only)",
)
def update_application_status(
    application_id: UUID,
    payload: ApplicationStatusUpdate,
    _admin: CurrentAdmin,
    db: DatabaseSession,
) -> ApplicationOut:
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")
    application.status = payload.status
    db.commit()
    db.refresh(application)
    job = db.get(Job, application.job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job listing not found")
    return ApplicationOut(
        id=application.id,
        status=application.status,
        cover_letter=application.cover_letter,
        created_at=application.created_at,
        job=job,
    )
