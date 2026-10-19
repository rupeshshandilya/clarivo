from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from clarivo.modules.users.api.student_schemas import ExplanationStyle, PreferredLanguage


class DoubtStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    ANSWERED = "answered"
    FAILED = "failed"


class UnderstandingStatus(StrEnum):
    UNREVIEWED = "unreviewed"
    UNDERSTOOD = "understood"
    NEEDS_REVISION = "needs_revision"


class DoubtCreate(BaseModel):
    lecture_id: UUID
    timestamp_seconds: int = Field(ge=0)
    question: str = Field(min_length=1, max_length=4000)
    language: PreferredLanguage | None = None
    explanation_style: ExplanationStyle | None = None
    parent_doubt_id: UUID | None = None
    selection_x: float | None = Field(default=None, ge=0, le=1)
    selection_y: float | None = Field(default=None, ge=0, le=1)
    selection_width: float | None = Field(default=None, gt=0, le=1)
    selection_height: float | None = Field(default=None, gt=0, le=1)

    @model_validator(mode="after")
    def validate_selection(self) -> "DoubtCreate":
        selection = (
            self.selection_x,
            self.selection_y,
            self.selection_width,
            self.selection_height,
        )
        if any(value is not None for value in selection) and not all(
            value is not None for value in selection
        ):
            raise ValueError("All frame selection coordinates are required together")
        if (
            self.selection_x is not None
            and self.selection_width is not None
            and self.selection_x + self.selection_width > 1
        ):
            raise ValueError("Frame selection exceeds the horizontal boundary")
        if (
            self.selection_y is not None
            and self.selection_height is not None
            and self.selection_y + self.selection_height > 1
        ):
            raise ValueError("Frame selection exceeds the vertical boundary")
        return self


class FollowUpCreate(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    language: PreferredLanguage | None = None
    explanation_style: ExplanationStyle | None = None


class UnderstandingUpdate(BaseModel):
    understanding_status: UnderstandingStatus


class DoubtResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    student_id: UUID
    lecture_id: UUID
    parent_doubt_id: UUID | None
    timestamp_seconds: int
    question: str
    answer: str | None
    answer_error: str | None
    status: DoubtStatus
    language: PreferredLanguage
    explanation_style: ExplanationStyle
    understanding_status: UnderstandingStatus
    selection_x: float | None
    selection_y: float | None
    selection_width: float | None
    selection_height: float | None
    created_at: datetime
    updated_at: datetime


class SuggestedQuestionsResponse(BaseModel):
    questions: list[str]

