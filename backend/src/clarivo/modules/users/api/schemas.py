from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class InstitutionType(StrEnum):
    SCHOOL = "school"
    COACHING_CENTER = "coaching_center"
    INSTITUTE = "institute"
    UNIVERSITY = "university"


class TeacherCreate(BaseModel):
    display_name: str = Field(
        min_length=1, max_length=160, examples=["Anita Sharma"]
    )
    email: str | None = Field(default=None, max_length=320, examples=["anita@example.com"])
    institution_name: str = Field(
        min_length=1, max_length=200, examples=["North Star School"]
    )
    institution_type: InstitutionType = Field(examples=[InstitutionType.SCHOOL])


class TeacherUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=160)
    email: str | None = Field(default=None, max_length=320)
    institution_name: str | None = Field(default=None, min_length=1, max_length=200)
    institution_type: InstitutionType | None = None


class TeacherResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    display_name: str
    email: str | None
    institution_name: str
    institution_type: InstitutionType
    created_at: datetime
    updated_at: datetime

