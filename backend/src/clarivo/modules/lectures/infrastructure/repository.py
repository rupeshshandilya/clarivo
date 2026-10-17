from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.modules.lectures.infrastructure.models import CourseModel, LectureModel
from clarivo.shared.exceptions import ResourceNotFoundError


class LectureRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_course(self, teacher_id: UUID, values: Mapping[str, Any]) -> CourseModel:
        course = CourseModel(teacher_id=teacher_id, **values)
        self.session.add(course)
        await self.session.commit()
        await self.session.refresh(course)
        return course

    async def list_courses(self, teacher_id: UUID) -> list[CourseModel]:
        result = await self.session.scalars(
            select(CourseModel)
            .where(CourseModel.teacher_id == teacher_id)
            .order_by(CourseModel.created_at.desc())
        )
        return list(result)

    async def get_course(self, teacher_id: UUID, course_id: UUID) -> CourseModel:
        course = await self.session.scalar(
            select(CourseModel).where(
                CourseModel.id == course_id, CourseModel.teacher_id == teacher_id
            )
        )
        if course is None:
            raise ResourceNotFoundError("Course not found")
        return course

    async def update_course(
        self, teacher_id: UUID, course_id: UUID, values: Mapping[str, Any]
    ) -> CourseModel:
        course = await self.get_course(teacher_id, course_id)
        for field, value in values.items():
            setattr(course, field, value)
        await self.session.commit()
        await self.session.refresh(course)
        return course

    async def delete_course(self, teacher_id: UUID, course_id: UUID) -> None:
        course = await self.get_course(teacher_id, course_id)
        await self.session.delete(course)
        await self.session.commit()

    async def count_course_lectures(self, teacher_id: UUID, course_id: UUID) -> int:
        count = await self.session.scalar(
            select(func.count(LectureModel.id)).where(
                LectureModel.teacher_id == teacher_id, LectureModel.course_id == course_id
            )
        )
        return count or 0

    async def create_lecture(
        self, teacher_id: UUID, course_id: UUID, values: Mapping[str, Any]
    ) -> LectureModel:
        lecture = LectureModel(teacher_id=teacher_id, course_id=course_id, **values)
        self.session.add(lecture)
        await self.session.commit()
        await self.session.refresh(lecture)
        return lecture

    async def list_lectures(
        self, teacher_id: UUID, course_id: UUID | None = None
    ) -> list[LectureModel]:
        statement = select(LectureModel).where(LectureModel.teacher_id == teacher_id)
        if course_id is not None:
            statement = statement.where(LectureModel.course_id == course_id)
        result = await self.session.scalars(statement.order_by(LectureModel.created_at.desc()))
        return list(result)

    async def get_lecture(self, teacher_id: UUID, lecture_id: UUID) -> LectureModel:
        lecture = await self.session.scalar(
            select(LectureModel).where(
                LectureModel.id == lecture_id, LectureModel.teacher_id == teacher_id
            )
        )
        if lecture is None:
            raise ResourceNotFoundError("Lecture not found")
        return lecture

    async def update_lecture(
        self, teacher_id: UUID, lecture_id: UUID, values: Mapping[str, Any]
    ) -> LectureModel:
        lecture = await self.get_lecture(teacher_id, lecture_id)
        for field, value in values.items():
            setattr(lecture, field, value)
        await self.session.commit()
        await self.session.refresh(lecture)
        return lecture

    async def delete_lecture(self, teacher_id: UUID, lecture_id: UUID) -> None:
        lecture = await self.get_lecture(teacher_id, lecture_id)
        await self.session.delete(lecture)
        await self.session.commit()

