from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LectureStatus(StrEnum):
    DRAFT = "draft"
    UPLOADED = "uploaded"
    QUEUED = "queued"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    PUBLISHED = "published"


class CourseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    subject: str = Field(min_length=1, max_length=120)
    level: str | None = Field(default=None, max_length=120)
    description: str | None = None


class CourseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    subject: str | None = Field(default=None, min_length=1, max_length=120)
    level: str | None = Field(default=None, max_length=120)
    description: str | None = None


class CourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    teacher_id: UUID
    title: str
    subject: str
    level: str | None
    description: str | None
    created_at: datetime
    updated_at: datetime


class LectureCreate(BaseModel):
    course_id: UUID
    title: str = Field(min_length=1, max_length=240)
    description: str | None = None


class LectureUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = None


class LectureResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    teacher_id: UUID
    course_id: UUID
    title: str
    description: str | None
    status: LectureStatus
    original_filename: str | None
    video_content_type: str | None
    video_size_bytes: int | None
    duration_seconds: int | None
    processing_progress: int
    processing_error: str | None
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ProcessingStatusResponse(BaseModel):
    lecture_id: UUID
    status: LectureStatus
    progress: int = Field(ge=0, le=100)
    error: str | None

