from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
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
    transcript_past_context_seconds: int = Field(default=120, ge=0)
    transcript_future_context_seconds: int = Field(default=180, ge=0)
    auto_save_doubts: bool = True
    max_video_upload_bytes: int = Field(default=5 * 1024 * 1024 * 1024, gt=0)
    video_storage_path: Path = Path("storage/videos")
    processed_storage_path: Path = Path("storage/processed")
    worker_poll_interval_seconds: float = Field(default=2.0, gt=0)
    worker_lease_seconds: int = Field(default=900, ge=30)
    worker_max_attempts: int = Field(default=3, ge=1)
    openrouter_api_key: SecretStr | None = None
    tutor_model: str = "deepseek/deepseek-v4.1-flash"
    tutor_request_timeout_seconds: float = Field(default=60, ge=10, le=180)
    tutor_max_tokens: int = Field(default=1_200, ge=64, le=4_000)
    tutor_context_max_characters: int = Field(default=12_000, ge=1_000, le=50_000)
    tutor_frame_max_width: int = Field(default=1_280, ge=320, le=2_560)
    tutor_frame_jpeg_quality: int = Field(default=80, ge=40, le=95)
    transcription_model: str = "openai/whisper-large-v3"
    transcription_chunk_seconds: int = Field(default=300, ge=60, le=600)
    transcription_chunk_overlap_seconds: int = Field(default=2, ge=0, le=10)
    transcription_request_timeout_seconds: float = Field(default=90, ge=30, le=300)
    media_cpu_threads: int = Field(default=2, ge=1, le=4)
    keyframe_interval_seconds: int = Field(default=60, ge=10)


@lru_cache
def get_settings() -> Settings:
    return Settings()

