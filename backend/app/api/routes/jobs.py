from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select

from app.api.deps import CurrentAdmin, DatabaseSession
from app.models.job import Job
from app.schemas.jobs import EmploymentType, JobCreate, JobOut, JobPage, JobUpdate

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post(
    "",
    response_model=JobOut,
    status_code=status.HTTP_201_CREATED,
    summary="Publish a job listing (administrator only)",
)
def create_job(payload: JobCreate, _admin: CurrentAdmin, db: DatabaseSession) -> Job:
    job = Job(**payload.model_dump())
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("", response_model=JobPage, summary="Search and filter job listings")
def list_jobs(
    db: DatabaseSession,
    q: Annotated[
        str | None,
        Query(max_length=120, description="Title, company, or description"),
    ] = None,
    location: Annotated[str | None, Query(max_length=160)] = None,
    employment_type: EmploymentType | None = None,
    remote: bool | None = None,
    min_salary: Annotated[Decimal | None, Query(ge=0)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> JobPage:
    statement = select(Job).where(Job.is_active.is_(True))
    if q and q.strip():
        search = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Job.title.ilike(search),
                Job.company.ilike(search),
                Job.description.ilike(search),
            )
        )
    if location and location.strip():
        statement = statement.where(Job.location.ilike(f"%{location.strip()}%"))
    if employment_type:
        statement = statement.where(Job.employment_type == employment_type)
    if remote is not None:
        statement = statement.where(Job.is_remote.is_(remote))
    if min_salary is not None:
        statement = statement.where(Job.salary_max >= min_salary)

    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    items = db.scalars(
        statement.order_by(Job.posted_at.desc(), Job.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return JobPage(items=items, page=page, page_size=page_size, total=total)


@router.get("/{job_id}", response_model=JobOut, summary="Get a job listing")
def read_job(job_id: UUID, db: DatabaseSession) -> Job:
    job = db.get(Job, job_id)
    if job is None or not job.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job listing not found",
        )
    return job


@router.patch(
    "/{job_id}",
    response_model=JobOut,
    summary="Update a job listing (administrator only)",
)
def update_job(
    job_id: UUID,
    payload: JobUpdate,
    _admin: CurrentAdmin,
    db: DatabaseSession,
) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job listing not found")
    updates = payload.model_dump(exclude_unset=True)
    salary_min = updates.get("salary_min", job.salary_min)
    salary_max = updates.get("salary_max", job.salary_max)
    if salary_min is not None and salary_max is not None and salary_min > salary_max:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="salary_min cannot exceed salary_max",
        )
    for field, value in updates.items():
        setattr(job, field, value)
    db.commit()
    db.refresh(job)
    return job


@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate a job listing (administrator only)",
)
def deactivate_job(job_id: UUID, _admin: CurrentAdmin, db: DatabaseSession) -> None:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job listing not found")
    job.is_active = False
    db.commit()
