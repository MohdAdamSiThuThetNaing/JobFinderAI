from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select

from app.api.deps import CurrentAdmin, DatabaseSession
from app.models.job import Job
from app.models.user import User
from app.schemas.admin import (
    AdminJobPage,
    AdminUserOut,
    AdminUserPage,
    UserStatusUpdate,
)

router = APIRouter(prefix="/admin", tags=["administration"])


@router.get("/jobs", response_model=AdminJobPage, summary="List all jobs (administrator only)")
def list_admin_jobs(
    _admin: CurrentAdmin,
    db: DatabaseSession,
    q: Annotated[str | None, Query(max_length=120)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> AdminJobPage:
    statement = select(Job)
    if q and q.strip():
        search = f"%{q.strip()}%"
        statement = statement.where(
            or_(
                Job.title.ilike(search),
                Job.company.ilike(search),
                Job.location.ilike(search),
            )
        )

    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    jobs = db.scalars(
        statement.order_by(Job.posted_at.desc(), Job.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return AdminJobPage(items=jobs, page=page, page_size=page_size, total=total)


@router.get(
    "/users",
    response_model=AdminUserPage,
    summary="List user accounts (administrator only)",
)
def list_admin_users(
    _admin: CurrentAdmin,
    db: DatabaseSession,
    q: Annotated[str | None, Query(max_length=120)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> AdminUserPage:
    statement = select(User)
    if q and q.strip():
        search = f"%{q.strip()}%"
        statement = statement.where(
            or_(User.full_name.ilike(search), User.email.ilike(search))
        )

    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    users = db.scalars(
        statement.order_by(User.created_at.desc(), User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return AdminUserPage(items=users, page=page, page_size=page_size, total=total)


@router.patch(
    "/users/{user_id}/status",
    response_model=AdminUserOut,
    summary="Enable or disable a user account (administrator only)",
)
def update_user_status(
    user_id: UUID,
    payload: UserStatusUpdate,
    admin: CurrentAdmin,
    db: DatabaseSession,
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User account not found")
    if not payload.is_active and user.is_active:
        if user.id == admin.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Administrators cannot disable their own account",
            )
        if user.is_admin:
            active_admins = db.scalar(
                select(func.count())
                .select_from(User)
                .where(
                    User.is_admin.is_(True),
                    User.is_active.is_(True),
                    User.id != user.id,
                )
            ) or 0
            if active_admins == 0:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot disable the last active administrator",
                )

    user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return user
