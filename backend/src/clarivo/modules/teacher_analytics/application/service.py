from uuid import UUID

from sqlalchemy import func, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.modules.lectures.infrastructure.models import CourseModel, LectureModel
from clarivo.modules.lectures.infrastructure.repository import LectureRepository
from clarivo.modules.teacher_analytics.api.schemas import AnalyticsOverview
from clarivo.modules.users.infrastructure.models import TeacherModel
from clarivo.modules.users.infrastructure.repository import TeacherRepository
from clarivo.shared.exceptions import ResourceNotFoundError


class TeacherAnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def overview(self, teacher_id: UUID) -> AnalyticsOverview:
        course_count = (
            select(func.count(CourseModel.id)).where(CourseModel.teacher_id == teacher_id)
        ).scalar_subquery()
        lecture_stats = (
            select(
                func.count(LectureModel.id).label("total"),
                func.count(LectureModel.id)
                .filter(LectureModel.status == "published")
                .label("published"),
                func.count(LectureModel.id)
                .filter(LectureModel.status.in_(["queued", "processing"]))
                .label("processing"),
            )
            .where(LectureModel.teacher_id == teacher_id)
            .subquery()
        )
        result = (
            await self.session.execute(
                select(
                    course_count,
                    lecture_stats.c.total,
                    lecture_stats.c.published,
                    lecture_stats.c.processing,
                )
                .select_from(TeacherModel)
                .join(lecture_stats, true())
                .where(TeacherModel.id == teacher_id)
            )
        ).one_or_none()
        if result is None:
            raise ResourceNotFoundError("Teacher not found")
        courses, lectures, published, processing = result
        return AnalyticsOverview(
            teacher_id=teacher_id,
            courses=courses,
            lectures=lectures,
            published_lectures=published,
            processing_lectures=processing,
        )

    async def validate_scope(
        self,
        teacher_id: UUID,
        course_id: UUID | None = None,
        lecture_id: UUID | None = None,
    ) -> None:
        repository = LectureRepository(self.session)
        if lecture_id is not None:
            lecture = await repository.get_lecture(teacher_id, lecture_id)
            if course_id is not None and lecture.course_id != course_id:
                raise ResourceNotFoundError("Lecture not found in the selected course")
        elif course_id is not None:
            await repository.get_course(teacher_id, course_id)
        else:
            await TeacherRepository(self.session).get(teacher_id)

