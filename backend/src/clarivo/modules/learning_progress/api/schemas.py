from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProgressUpdate(BaseModel):
    position_seconds: int = Field(ge=0)
    watched_seconds: int = Field(default=0, ge=0)
    completed: bool = False


class ProgressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    student_id: UUID
    lecture_id: UUID
    position_seconds: int
    watched_seconds: int
    completed: bool
    last_watched_at: datetime
    created_at: datetime
    updated_at: datetime

