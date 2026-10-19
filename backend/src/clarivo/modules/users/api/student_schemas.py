from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PreferredLanguage(StrEnum):
    ENGLISH = "english"
    HINDI = "hindi"
    HINGLISH = "hinglish"


class ExplanationStyle(StrEnum):
    SIMPLE = "simple"
    EXAMPLE = "example"
    STEP_BY_STEP = "step_by_step"
    ANALOGY = "analogy"
    VISUAL = "visual"


class StudentCreate(BaseModel):
    display_name: str = Field(min_length=1, max_length=160, examples=["Aarav Mehta"])
    email: str | None = Field(default=None, max_length=320, examples=["aarav@example.com"])
    institution_name: str | None = Field(
        default=None, max_length=200, examples=["North Star School"]
    )
    education_level: str | None = Field(default=None, max_length=120, examples=["Grade 10"])
    preferred_language: PreferredLanguage = PreferredLanguage.ENGLISH
    explanation_style: ExplanationStyle = ExplanationStyle.SIMPLE


class StudentUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=160)
    email: str | None = Field(default=None, max_length=320)
    institution_name: str | None = Field(default=None, max_length=200)
    education_level: str | None = Field(default=None, max_length=120)
    preferred_language: PreferredLanguage | None = None
    explanation_style: ExplanationStyle | None = None


class StudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    display_name: str
    email: str | None
    institution_name: str | None
    education_level: str | None
    preferred_language: PreferredLanguage
    explanation_style: ExplanationStyle
    created_at: datetime
    updated_at: datetime

