from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.users import UserOut


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class SocialLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["google", "facebook"]
    credential: str = Field(min_length=10, max_length=8192)
    nonce: str | None = Field(default=None, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut
