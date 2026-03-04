from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(default="AI LMS Feedback API", validation_alias="APP_NAME")
    app_env: str = Field(default="development", validation_alias="APP_ENV")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")

    postgres_user: str = Field(default="postgres", validation_alias="POSTGRES_USER")
    postgres_password: str = Field(default="postgres", validation_alias="POSTGRES_PASSWORD")
    postgres_db: str = Field(default="lms_feedback", validation_alias="POSTGRES_DB")
    postgres_host: str = Field(default="localhost", validation_alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, validation_alias="POSTGRES_PORT")

    database_url: str | None = Field(default="sqlite:///./lms.db", validation_alias="DATABASE_URL")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def sqlalchemy_database_uri(self) -> str:
        raw_url = self.database_url or (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
        return _normalize_sqlalchemy_url(raw_url)

    @property
    def alembic_database_uri(self) -> str:
        sqlalchemy_url = self.sqlalchemy_database_uri
        if sqlalchemy_url.startswith("postgresql+asyncpg://"):
            return sqlalchemy_url.replace("+asyncpg", "+psycopg", 1)
        if sqlalchemy_url.startswith("sqlite+aiosqlite://"):
            return sqlalchemy_url.replace("+aiosqlite", "", 1)
        return sqlalchemy_url


def _normalize_sqlalchemy_url(raw_url: str) -> str:
    if raw_url.startswith("sqlite:///"):
        return raw_url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if raw_url.startswith("postgresql+psycopg://"):
        return raw_url.replace("+psycopg", "+asyncpg", 1)
    return raw_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
