from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    INTERNAL_SERVICE_SECRET: SecretStr = Field(..., min_length=32)
    SECRET_KEY_DJANGO: SecretStr = Field(..., min_length=32)
    DEBUG: bool = True
    ALLOWED_HOSTS: str = "localhost,127.0.0.1"

    DEVBOARD_ISSUE_TRACKER_URL: str = Field(..., min_length=1)
    DATABASE_URL: str = Field(..., min_length=1)
    DEVBOARD_AUTH_URL: str = Field(..., min_length=1)
    DEVBOARD_EMAIL_URL: str = Field(..., min_length=1)
    DEVBOARD_INTEGRATIONS_URL: str = Field(..., min_length=1)
    DEVBOARD_ANALYTICS_URL: str = Field(..., min_length=1)
    DEVBOARD_CHAT_URL: str = Field(..., min_length=1)
    DEVBOARD_FILES_URL: str = Field(..., min_length=1)
    MAX_FILE_SIZE_BYTES: int = 5 * 1024 * 1024
    JWT_SECRET_KEY: SecretStr = Field(..., min_length=32)
    ALGORITHM: str = Field(default="HS256")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


try:
    settings = Settings()
except Exception as e:
    print(e)
    raise SystemExit(1)
