
from pydantic_settings import BaseSettings, SettingsConfigDict
import secrets


class Settings(BaseSettings):

    # Application Settings
    APP_NAME: str = "Tomato Live API"
    DEBUG: bool = True

    # Database Settings
    DATABASE_URL: str = (
        "postgresql+psycopg://postgres:password@localhost:5432/tomato_live"
    )

    # Redis Settings
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT Authentication Settings
    JWT_SECRET_KEY: str = secrets.token_urlsafe(48)
    JWT_ALGORITHM: str = "HS256"

    # Access Token
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Refresh Token
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
