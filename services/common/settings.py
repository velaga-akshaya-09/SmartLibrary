from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve repo root .env when running locally outside Docker.
REPO_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = REPO_ROOT / ".env"


class CommonSettings(BaseSettings):
    """Shared settings inherited by Auth and Module 1-4 services."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE) if ENV_FILE.exists() else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    mongo_uri: str = "mongodb://mongo:27017"
    mongo_db_name: str = "smart_library"

    jwt_secret_key: str = "change-me-in-env"
    jwt_refresh_secret_key: str = "change-me-refresh-in-env"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # Secure by default: enforce JWT + role check on every Module 1-4 call.
    auth_enabled: bool = True
