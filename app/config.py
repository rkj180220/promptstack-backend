from __future__ import annotations

from pydantic_settings import BaseSettings
from pydantic import AnyHttpUrl, field_validator
from typing import List


class Settings(BaseSettings):
    app_name: str = "PromptStack API"
    environment: str = "dev"  # dev|prod

    database_url: str = "sqlite:///./dev.db"

    api_cors_origins: List[AnyHttpUrl] | List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:3001",
    ]

    # Auth service URL
    auth_service_url: str = "http://localhost:8001"

    # OIDC/JWT config (optional for dev)
    oidc_issuer: str | None = None
    oidc_audience: str | None = None
    oidc_jwks_url: str | None = None

    # Dev header auth allows overriding identity
    allow_dev_headers: bool = True

    class Config:
        env_prefix = "API_"
        env_file = ".env"

    @field_validator("api_cors_origins", mode="before")
    @classmethod
    def split_cors(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v


settings = Settings()  # type: ignore[call-arg]


