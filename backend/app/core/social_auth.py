from functools import lru_cache
from typing import Literal
from urllib.error import URLError

import httpx
import jwt
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.id_token import verify_oauth2_token
from pydantic import BaseModel, EmailStr, Field, ValidationError

from app.core.config import Settings

FACEBOOK_ISSUER = "https://www.facebook.com"
FACEBOOK_JWKS_URL = "https://www.facebook.com/.well-known/oauth/openid/jwks/"


class SocialAuthConfigurationError(RuntimeError):
    pass


class InvalidSocialCredential(ValueError):
    pass


class SocialProviderUnavailable(RuntimeError):
    pass


class SocialProfile(BaseModel):
    provider: Literal["google", "facebook"]
    subject: str = Field(min_length=1, max_length=255)
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    email_verified: bool


def _profile(
    provider: Literal["google", "facebook"],
    subject: object,
    email: object,
    full_name: object,
    *,
    email_verified: bool,
) -> SocialProfile:
    if not isinstance(email, str) or not email.strip():
        raise InvalidSocialCredential("The provider did not return an email address.")
    fallback_name = email.partition("@")[0]
    name = full_name.strip() if isinstance(full_name, str) else ""
    if len(name) < 2:
        name = f"{fallback_name} User"
    try:
        return SocialProfile(
            provider=provider,
            subject=subject,
            email=email.strip().lower(),
            full_name=name[:120],
            email_verified=email_verified,
        )
    except ValidationError:
        raise InvalidSocialCredential("The provider returned an invalid profile.") from None


def verify_google_credential(credential: str, settings: Settings) -> SocialProfile:
    client_id = settings.google_server_client_id
    if not client_id:
        raise SocialAuthConfigurationError(
            "Google sign-in is not configured on the backend."
        )
    try:
        claims = verify_oauth2_token(
            credential,
            GoogleRequest(),
            audience=client_id,
        )
    except TransportError:
        raise SocialProviderUnavailable(
            "Google sign-in verification is temporarily unavailable."
        ) from None
    except (ValueError, GoogleAuthError):
        raise InvalidSocialCredential("Invalid Google sign-in credential.") from None

    if claims.get("email_verified") is not True:
        raise InvalidSocialCredential("Google must verify the account email.")
    return _profile(
        "google",
        claims.get("sub"),
        claims.get("email"),
        claims.get("name"),
        email_verified=True,
    )


@lru_cache(maxsize=1)
def _facebook_jwk_client() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(FACEBOOK_JWKS_URL, timeout=8)


def _verify_facebook_limited_token(
    credential: str,
    nonce: str | None,
    app_id: str,
) -> SocialProfile:
    if not nonce:
        raise InvalidSocialCredential("Facebook sign-in is missing its nonce.")
    try:
        signing_key = _facebook_jwk_client().get_signing_key_from_jwt(credential)
        claims = jwt.decode(
            credential,
            signing_key.key,
            algorithms=["RS256"],
            audience=app_id,
            issuer=FACEBOOK_ISSUER,
            options={"require": ["exp", "iat", "sub", "nonce"]},
        )
    except (jwt.PyJWKClientConnectionError, URLError):
        raise SocialProviderUnavailable(
            "Facebook sign-in verification is temporarily unavailable."
        ) from None
    except (jwt.PyJWTError, ValueError):
        raise InvalidSocialCredential("Invalid Facebook sign-in credential.") from None

    if claims.get("nonce") != nonce:
        raise InvalidSocialCredential("Invalid Facebook sign-in nonce.")
    return _profile(
        "facebook",
        claims.get("sub"),
        claims.get("email"),
        claims.get("name"),
        email_verified=True,
    )


def _facebook_json(
    client: httpx.Client,
    url: str,
    params: dict[str, str],
) -> dict[str, object]:
    try:
        response = client.get(url, params=params)
    except httpx.RequestError:
        raise SocialProviderUnavailable(
            "Facebook sign-in verification is temporarily unavailable."
        ) from None
    if response.status_code in {400, 401, 403}:
        raise InvalidSocialCredential("Invalid Facebook sign-in credential.")
    if not response.is_success:
        raise SocialProviderUnavailable(
            "Facebook sign-in verification is temporarily unavailable."
        )
    try:
        data = response.json()
    except ValueError:
        raise SocialProviderUnavailable(
            "Facebook returned an invalid verification response."
        ) from None
    if not isinstance(data, dict):
        raise SocialProviderUnavailable(
            "Facebook returned an invalid verification response."
        )
    return data


def _verify_facebook_access_token(
    credential: str,
    settings: Settings,
) -> SocialProfile:
    app_id = settings.facebook_app_id
    app_secret = settings.facebook_app_secret
    if not app_id or app_secret is None or not app_secret.get_secret_value():
        raise SocialAuthConfigurationError(
            "Facebook access-token verification is not configured on the backend."
        )

    app_access_token = f"{app_id}|{app_secret.get_secret_value()}"
    with httpx.Client(timeout=8) as client:
        debug = _facebook_json(
            client,
            "https://graph.facebook.com/debug_token",
            {"input_token": credential, "access_token": app_access_token},
        )
        token_data = debug.get("data")
        if not isinstance(token_data, dict):
            raise InvalidSocialCredential("Invalid Facebook sign-in credential.")
        if (
            token_data.get("is_valid") is not True
            or str(token_data.get("app_id")) != app_id
            or not isinstance(token_data.get("user_id"), str)
        ):
            raise InvalidSocialCredential("Invalid Facebook sign-in credential.")

        profile = _facebook_json(
            client,
            "https://graph.facebook.com/me",
            {
                "fields": "id,name,email",
                "access_token": credential,
            },
        )

    if profile.get("id") != token_data["user_id"]:
        raise InvalidSocialCredential("Invalid Facebook sign-in credential.")
    return _profile(
        "facebook",
        profile.get("id"),
        profile.get("email"),
        profile.get("name"),
        email_verified=True,
    )


def verify_facebook_credential(
    credential: str,
    nonce: str | None,
    settings: Settings,
) -> SocialProfile:
    app_id = settings.facebook_app_id
    if not app_id:
        raise SocialAuthConfigurationError(
            "Facebook sign-in is not configured on the backend."
        )
    if credential.count(".") == 2:
        return _verify_facebook_limited_token(credential, nonce, app_id)
    return _verify_facebook_access_token(credential, settings)
