from uuid import UUID

from pydantic import BaseModel, Field


class AnalyticsOverview(BaseModel):
    teacher_id: UUID
    courses: int
    lectures: int
    published_lectures: int
    processing_lectures: int
    total_questions: int = 0
    total_students: int = 0


class ConfusionHotspot(BaseModel):
    lecture_id: UUID
    timestamp_seconds: int = Field(ge=0)
    question_count: int = Field(ge=0)
    summary: str


class FrequentQuestion(BaseModel):
    lecture_id: UUID
    question: str
    occurrences: int = Field(ge=1)


class DifficultConcept(BaseModel):
    concept: str
    question_count: int = Field(ge=0)
    misunderstanding_rate: float = Field(ge=0, le=1)


class FailedExplanation(BaseModel):
    lecture_id: UUID
    timestamp_seconds: int = Field(ge=0)
    alternative_explanation_requests: int = Field(ge=0)


class FoundationGap(BaseModel):
    prerequisite_concept: str
    affected_concept: str
    affected_students: int = Field(ge=0)


class TeacherRecommendation(BaseModel):
    category: str
    message: str
    lecture_id: UUID | None = None
    timestamp_seconds: int | None = Field(default=None, ge=0)


class StudentProgressSummary(BaseModel):
    active_students: int = Field(ge=0)
    lecture_completions: int = Field(ge=0)
    understanding_checks: int = Field(ge=0)
    correct_check_rate: float | None = Field(default=None, ge=0, le=1)


class AnalyticsListResponse[T](BaseModel):
    items: list[T]
    total: int

