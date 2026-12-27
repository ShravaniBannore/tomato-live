
import secrets
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Application Settings
    APP_NAME: str = "Tomato Live API"
    DEBUG: bool = True
    APP_VERSION: str = "1.0.0"

    # Evaluation Settings
    ENABLE_EVAL_ENDPOINTS: bool = False

    # PostgreSQL Database Settings
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "tomato_live"

    # Redis Settings
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT Authentication Settings
    JWT_SECRET_KEY: str = secrets.token_urlsafe(48)
    JWT_ALGORITHM: str = "HS256"

    # Access Token Settings
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 43200

    # Refresh Token Settings
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # CORS Settings
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # Pydantic Configuration
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
