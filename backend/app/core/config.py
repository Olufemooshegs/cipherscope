"""Application configuration."""

from __future__ import annotations

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_SECRETS = frozenset(
    {
        "dev-secret-key-do-not-use-in-prod",
        "change-me-generate-with-openssl-rand-hex-32",
    }
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "CipherScope"
    API_V1_STR: str = "/api/v1"

    DATABASE_URL: str = (
        "postgresql+asyncpg://cipherscope:cipherscope@localhost:15432/cipherscope"
    )

    SECRET_KEY: str = "dev-secret-key-do-not-use-in-prod"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    ENVIRONMENT: str = "development"
    FRONTEND_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    def get_frontend_origins_list(self) -> list[str]:
        return [o.strip() for o in self.FRONTEND_ORIGINS.split(",") if o.strip()]

    @model_validator(mode="after")
    def _reject_default_secret_in_production(self) -> Settings:
        if self.is_production and self.SECRET_KEY in _DEFAULT_SECRETS:
            raise ValueError(
                "SECRET_KEY must not be a placeholder value when "
                "ENVIRONMENT=production. Generate one with 'openssl rand -hex 32'."
            )
        return self


settings = Settings()
