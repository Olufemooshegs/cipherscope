"""Application configuration."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "CipherScope"
    API_V1_STR: str = "/api/v1"

    # Default to the local docker-compose DB
    DATABASE_URL: str = (
        "postgresql+asyncpg://cipherscope:cipherscope@localhost:15432/cipherscope"
    )

    # Security (in production, generate a strong random string)
    SECRET_KEY: str = "dev-secret-key-do-not-use-in-prod"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day


settings = Settings()
