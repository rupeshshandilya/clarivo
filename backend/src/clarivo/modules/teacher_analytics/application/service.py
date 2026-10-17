from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.modules.lectures.infrastructure.models import CourseModel, LectureModel
from clarivo.modules.lectures.infrastructure.repository import LectureRepository
from clarivo.modules.teacher_analytics.api.schemas import AnalyticsOverview
from clarivo.modules.users.infrastructure.repository import TeacherRepository


class TeacherAnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def overview(self, teacher_id: UUID) -> AnalyticsOverview:
        await TeacherRepository(self.session).get(teacher_id)
        courses = await self.session.scalar(
            select(func.count(CourseModel.id)).where(CourseModel.teacher_id == teacher_id)
        )
        lectures = await self.session.scalar(
            select(func.count(LectureModel.id)).where(LectureModel.teacher_id == teacher_id)
        )
        published = await self.session.scalar(
            select(func.count(LectureModel.id)).where(
                LectureModel.teacher_id == teacher_id, LectureModel.status == "published"
            )
        )
        processing = await self.session.scalar(
            select(func.count(LectureModel.id)).where(
                LectureModel.teacher_id == teacher_id,
                LectureModel.status.in_(["queued", "processing"]),
            )
        )
        return AnalyticsOverview(
            teacher_id=teacher_id,
            courses=courses or 0,
            lectures=lectures or 0,
            published_lectures=published or 0,
            processing_lectures=processing or 0,
        )

    async def validate_scope(
        self,
        teacher_id: UUID,
        course_id: UUID | None = None,
        lecture_id: UUID | None = None,
    ) -> None:
        await TeacherRepository(self.session).get(teacher_id)
        repository = LectureRepository(self.session)
        if course_id is not None:
            await repository.get_course(teacher_id, course_id)
        if lecture_id is not None:
            await repository.get_lecture(teacher_id, lecture_id)

