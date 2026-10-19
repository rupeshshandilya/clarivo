from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.modules.lectures.infrastructure.models import (
    CourseModel,
    LectureFrameModel,
    LectureModel,
    TranscriptSegmentModel,
)
from clarivo.shared.exceptions import ResourceConflictError, ResourceNotFoundError
from clarivo.shared.pagination import before_cursor


class LectureRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_course(self, teacher_id: UUID, values: Mapping[str, Any]) -> CourseModel:
        course = CourseModel(teacher_id=teacher_id, **values)
        self.session.add(course)
        await self.session.commit()
        await self.session.refresh(course)
        return course

    async def list_courses(
        self, teacher_id: UUID, *, limit: int, cursor: UUID | None
    ) -> list[CourseModel]:
        statement = select(CourseModel).where(CourseModel.teacher_id == teacher_id)
        if cursor is not None:
            cursor_course = await self.get_course(teacher_id, cursor)
            statement = statement.where(
                before_cursor(
                    CourseModel.created_at,
                    CourseModel.id,
                    created_at=cursor_course.created_at,
                    resource_id=cursor_course.id,
                )
            )
        result = await self.session.scalars(
            statement.order_by(CourseModel.created_at.desc(), CourseModel.id.desc()).limit(limit)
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
        self,
        teacher_id: UUID,
        *,
        course_id: UUID | None,
        limit: int,
        cursor: UUID | None,
    ) -> list[LectureModel]:
        statement = select(LectureModel).where(LectureModel.teacher_id == teacher_id)
        if course_id is not None:
            statement = statement.where(LectureModel.course_id == course_id)
        if cursor is not None:
            cursor_lecture = await self.get_lecture(teacher_id, cursor)
            if course_id is not None and cursor_lecture.course_id != course_id:
                raise ResourceConflictError("Lecture cursor does not belong to the selected course")
            statement = statement.where(
                before_cursor(
                    LectureModel.created_at,
                    LectureModel.id,
                    created_at=cursor_lecture.created_at,
                    resource_id=cursor_lecture.id,
                )
            )
        result = await self.session.scalars(
            statement.order_by(LectureModel.created_at.desc(), LectureModel.id.desc()).limit(limit)
        )
        return list(result)

    async def get_lecture(
        self, teacher_id: UUID, lecture_id: UUID, *, for_update: bool = False
    ) -> LectureModel:
        statement = select(LectureModel).where(
            LectureModel.id == lecture_id, LectureModel.teacher_id == teacher_id
        )
        if for_update:
            statement = statement.with_for_update()
        lecture = await self.session.scalar(statement)
        if lecture is None:
            raise ResourceNotFoundError("Lecture not found")
        return lecture

    async def list_published(
        self,
        *,
        course_id: UUID | None,
        limit: int,
        cursor: UUID | None,
    ) -> list[LectureModel]:
        statement = select(LectureModel).where(LectureModel.status == "published")
        if course_id is not None:
            statement = statement.where(LectureModel.course_id == course_id)
        if cursor is not None:
            cursor_lecture = await self.get_published(cursor)
            if course_id is not None and cursor_lecture.course_id != course_id:
                raise ResourceConflictError("Lecture cursor does not belong to the selected course")
            statement = statement.where(
                before_cursor(
                    LectureModel.created_at,
                    LectureModel.id,
                    created_at=cursor_lecture.created_at,
                    resource_id=cursor_lecture.id,
                )
            )
        result = await self.session.scalars(
            statement.order_by(LectureModel.created_at.desc(), LectureModel.id.desc()).limit(limit)
        )
        return list(result)

    async def get_published(self, lecture_id: UUID) -> LectureModel:
        lecture = await self.session.scalar(
            select(LectureModel).where(
                LectureModel.id == lecture_id, LectureModel.status == "published"
            )
        )
        if lecture is None:
            raise ResourceNotFoundError("Published lecture not found")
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

    async def list_transcript_segments(
        self,
        teacher_id: UUID,
        lecture_id: UUID,
        *,
        after_segment_index: int | None,
        limit: int,
    ) -> list[TranscriptSegmentModel]:
        await self.get_lecture(teacher_id, lecture_id)
        statement = select(TranscriptSegmentModel).where(
            TranscriptSegmentModel.lecture_id == lecture_id
        )
        if after_segment_index is not None:
            statement = statement.where(
                TranscriptSegmentModel.segment_index > after_segment_index
            )
        result = await self.session.scalars(
            statement.order_by(TranscriptSegmentModel.segment_index).limit(limit)
        )
        return list(result)

    async def update_transcript_segment(
        self,
        teacher_id: UUID,
        lecture_id: UUID,
        segment_id: UUID,
        text: str,
    ) -> TranscriptSegmentModel:
        await self.get_lecture(teacher_id, lecture_id)
        segment = await self.session.scalar(
            select(TranscriptSegmentModel).where(
                TranscriptSegmentModel.id == segment_id,
                TranscriptSegmentModel.lecture_id == lecture_id,
            )
        )
        if segment is None:
            raise ResourceNotFoundError("Transcript segment not found")
        segment.text = text.strip()
        await self.session.commit()
        await self.session.refresh(segment)
        return segment

    async def clear_video(self, lecture: LectureModel) -> LectureModel:
        await self.session.execute(
            delete(TranscriptSegmentModel).where(TranscriptSegmentModel.lecture_id == lecture.id)
        )
        await self.session.execute(
            delete(LectureFrameModel).where(LectureFrameModel.lecture_id == lecture.id)
        )
        lecture.status = "draft"
        lecture.video_path = None
        lecture.original_filename = None
        lecture.video_content_type = None
        lecture.video_size_bytes = None
        lecture.duration_seconds = None
        lecture.processing_progress = 0
        lecture.processing_error = None
        lecture.processing_started_at = None
        lecture.processing_lease_expires_at = None
        lecture.processing_worker_id = None
        lecture.processing_attempts = 0
        lecture.published_at = None
        await self.session.commit()
        await self.session.refresh(lecture)
        return lecture

    async def delete_lecture(self, teacher_id: UUID, lecture_id: UUID) -> None:
        lecture = await self.get_lecture(teacher_id, lecture_id)
        await self.session.delete(lecture)
        await self.session.commit()

