from fastapi import APIRouter

from app.api.deps import CurrentUser, DatabaseSession
from app.models.user import User
from app.schemas.users import UserOut, UserProfileUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut, summary="Get the current candidate profile")
def read_profile(current_user: CurrentUser) -> User:
    return current_user


@router.patch("/me", response_model=UserOut, summary="Update the current candidate profile")
def update_profile(
    payload: UserProfileUpdate,
    current_user: CurrentUser,
    db: DatabaseSession,
) -> User:
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "resume_url" and value is not None:
            value = str(value)
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return current_user
