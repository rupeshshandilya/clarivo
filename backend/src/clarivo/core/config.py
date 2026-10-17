from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="CLARIVO_",
        extra="ignore",
    )

    app_name: str = "Clarivo API"
    app_version: str = "0.1.0"
    environment: Literal["local", "test", "staging", "production"] = "local"
    api_prefix: str = "/api"
    log_level: str = "INFO"
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/clarivo"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    transcript_future_context_seconds: int = Field(default=300, ge=0)
    auto_save_doubts: bool = True
    max_video_upload_bytes: int = Field(default=5 * 1024 * 1024 * 1024, gt=0)
    video_storage_path: Path = Path("storage/videos")


@lru_cache
def get_settings() -> Settings:
    return Settings()

