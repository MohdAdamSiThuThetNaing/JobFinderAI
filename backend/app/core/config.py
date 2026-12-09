from functools import lru_cache
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    database_url: str
    jwt_secret_key: SecretStr
    access_token_expire_minutes: int = 30
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(default_factory=list)
    google_server_client_id: str | None = None
    facebook_app_id: str | None = None
    facebook_app_secret: SecretStr | None = None
    llm_api_key: SecretStr | None = None
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: int = 45

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET_KEY must contain at least 32 characters")
        return value

    @field_validator("access_token_expire_minutes")
    @classmethod
    def validate_token_expiry(cls, value: int) -> int:
        if value < 1:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive")
        return value

    @field_validator("llm_base_url")
    @classmethod
    def validate_llm_base_url(cls, value: str) -> str:
        normalized = value.rstrip("/")
        parsed = urlsplit(normalized)
        local_http_hostnames = {"localhost", "127.0.0.1", "::1"}
        if (
            not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError(
                "LLM_BASE_URL must be a valid provider URL without embedded credentials"
            )
        if parsed.scheme != "https" and not (
            parsed.scheme == "http" and parsed.hostname in local_http_hostnames
        ):
            raise ValueError("LLM_BASE_URL must use HTTPS except for localhost development")
        return normalized

    @field_validator("llm_timeout_seconds")
    @classmethod
    def validate_llm_timeout(cls, value: int) -> int:
        if value < 1 or value > 180:
            raise ValueError("LLM_TIMEOUT_SECONDS must be between 1 and 180")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
