import secrets

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import DatabaseSession
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.core.social_auth import (
    InvalidSocialCredential,
    SocialAuthConfigurationError,
    SocialProviderUnavailable,
    verify_facebook_credential,
    verify_google_credential,
)
from app.models.social_identity import SocialIdentity
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    SocialLoginRequest,
    TokenResponse,
)
from app.schemas.users import UserOut

router = APIRouter(prefix="/auth", tags=["authentication"])


def _token_response(user: User) -> TokenResponse:
    settings = get_settings()
    return TokenResponse(
        access_token=create_access_token(user.id),
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a candidate",
)
def register(payload: RegisterRequest, db: DatabaseSession):
    email = str(payload.email).lower()
    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from None
    db.refresh(user)
    return _token_response(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in and receive a bearer token",
)
def login(payload: LoginRequest, db: DatabaseSession):
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is disabled",
        )
    return _token_response(user)


@router.post(
    "/social",
    response_model=TokenResponse,
    summary="Sign in or register with Google or Facebook",
)
def social_login(payload: SocialLoginRequest, db: DatabaseSession) -> TokenResponse:
    settings = get_settings()
    try:
        if payload.provider == "google":
            profile = verify_google_credential(payload.credential, settings)
        else:
            profile = verify_facebook_credential(
                payload.credential,
                payload.nonce,
                settings,
            )
    except SocialAuthConfigurationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from None
    except InvalidSocialCredential:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The social sign-in credential is invalid or expired.",
        ) from None
    except SocialProviderUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from None

    identity = db.scalar(
        select(SocialIdentity).where(
            SocialIdentity.provider == profile.provider,
            SocialIdentity.provider_subject == profile.subject,
        )
    )
    if identity is not None:
        user = db.get(User, identity.user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="The social account is not linked to an active user.",
            )
    else:
        email = str(profile.email).lower()
        user = db.scalar(select(User).where(User.email == email))
        if user is not None and not profile.email_verified:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Verify your provider email before linking this account.",
            )
        if user is None:
            user = User(
                email=email,
                full_name=profile.full_name,
                hashed_password=hash_password(secrets.token_urlsafe(32)),
            )
            db.add(user)
            db.flush()

        db.add(
            SocialIdentity(
                user_id=user.id,
                provider=profile.provider,
                provider_subject=profile.subject,
            )
        )
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            identity = db.scalar(
                select(SocialIdentity).where(
                    SocialIdentity.provider == profile.provider,
                    SocialIdentity.provider_subject == profile.subject,
                )
            )
            if identity is None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email already exists.",
                ) from None
            user = db.get(User, identity.user_id)
            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="The social account is not linked to an active user.",
                ) from None
        else:
            db.refresh(user)

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is disabled",
        )
    return _token_response(user)
