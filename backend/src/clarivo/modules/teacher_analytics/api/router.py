from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.db.session import get_db_session
from clarivo.modules.teacher_analytics.api.schemas import (
    AnalyticsListResponse,
    AnalyticsOverview,
    ConfusionHotspot,
    DifficultConcept,
    FailedExplanation,
    FoundationGap,
    FrequentQuestion,
    StudentProgressSummary,
    TeacherRecommendation,
)
from clarivo.modules.teacher_analytics.application.service import TeacherAnalyticsService

router = APIRouter(prefix="/teachers/{teacher_id}/analytics", tags=["teacher analytics"])
Session = Annotated[AsyncSession, Depends(get_db_session)]
OptionalCourse = Annotated[UUID | None, Query()]
OptionalLecture = Annotated[UUID | None, Query()]


@router.get("/overview", response_model=AnalyticsOverview)
async def get_overview(teacher_id: UUID, session: Session) -> AnalyticsOverview:
    return await TeacherAnalyticsService(session).overview(teacher_id)


@router.get("/confusion-hotspots", response_model=AnalyticsListResponse[ConfusionHotspot])
async def get_confusion_hotspots(
    teacher_id: UUID,
    session: Session,
    course_id: OptionalCourse = None,
    lecture_id: OptionalLecture = None,
) -> AnalyticsListResponse[ConfusionHotspot]:
    await TeacherAnalyticsService(session).validate_scope(teacher_id, course_id, lecture_id)
    return AnalyticsListResponse(items=[], total=0)


@router.get("/frequent-questions", response_model=AnalyticsListResponse[FrequentQuestion])
async def get_frequent_questions(
    teacher_id: UUID,
    session: Session,
    course_id: OptionalCourse = None,
    lecture_id: OptionalLecture = None,
) -> AnalyticsListResponse[FrequentQuestion]:
    await TeacherAnalyticsService(session).validate_scope(teacher_id, course_id, lecture_id)
    return AnalyticsListResponse(items=[], total=0)


@router.get("/difficult-concepts", response_model=AnalyticsListResponse[DifficultConcept])
async def get_difficult_concepts(
    teacher_id: UUID,
    session: Session,
    course_id: OptionalCourse = None,
    lecture_id: OptionalLecture = None,
) -> AnalyticsListResponse[DifficultConcept]:
    await TeacherAnalyticsService(session).validate_scope(teacher_id, course_id, lecture_id)
    return AnalyticsListResponse(items=[], total=0)


@router.get("/failed-explanations", response_model=AnalyticsListResponse[FailedExplanation])
async def get_failed_explanations(
    teacher_id: UUID,
    session: Session,
    course_id: OptionalCourse = None,
    lecture_id: OptionalLecture = None,
) -> AnalyticsListResponse[FailedExplanation]:
    await TeacherAnalyticsService(session).validate_scope(teacher_id, course_id, lecture_id)
    return AnalyticsListResponse(items=[], total=0)


@router.get("/foundation-gaps", response_model=AnalyticsListResponse[FoundationGap])
async def get_foundation_gaps(
    teacher_id: UUID,
    session: Session,
    course_id: OptionalCourse = None,
) -> AnalyticsListResponse[FoundationGap]:
    await TeacherAnalyticsService(session).validate_scope(teacher_id, course_id)
    return AnalyticsListResponse(items=[], total=0)


@router.get("/recommendations", response_model=AnalyticsListResponse[TeacherRecommendation])
async def get_recommendations(
    teacher_id: UUID,
    session: Session,
    course_id: OptionalCourse = None,
    lecture_id: OptionalLecture = None,
) -> AnalyticsListResponse[TeacherRecommendation]:
    await TeacherAnalyticsService(session).validate_scope(teacher_id, course_id, lecture_id)
    return AnalyticsListResponse(items=[], total=0)


@router.get("/student-progress", response_model=StudentProgressSummary)
async def get_student_progress(
    teacher_id: UUID,
    session: Session,
    course_id: OptionalCourse = None,
) -> StudentProgressSummary:
    await TeacherAnalyticsService(session).validate_scope(teacher_id, course_id)
    return StudentProgressSummary(
        active_students=0,
        lecture_completions=0,
        understanding_checks=0,
        correct_check_rate=None,
    )

