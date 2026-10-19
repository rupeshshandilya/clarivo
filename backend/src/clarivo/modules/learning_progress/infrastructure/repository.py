from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.modules.learning_progress.infrastructure.models import LectureProgressModel
from clarivo.shared.exceptions import ResourceNotFoundError
from clarivo.shared.pagination import before_cursor
from clarivo.shared.time import utc_now


class ProgressRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def upsert(
        self, student_id: UUID, lecture_id: UUID, values: Mapping[str, Any]
    ) -> LectureProgressModel:
        progress = await self.session.scalar(
            select(LectureProgressModel).where(
                LectureProgressModel.student_id == student_id,
                LectureProgressModel.lecture_id == lecture_id,
            )
        )
        if progress is None:
            progress = LectureProgressModel(
                student_id=student_id,
                lecture_id=lecture_id,
                **values,
            )
            self.session.add(progress)
        else:
            for field, value in values.items():
                setattr(progress, field, value)
        progress.last_watched_at = utc_now()
        await self.session.commit()
        await self.session.refresh(progress)
        return progress

    async def get(self, student_id: UUID, lecture_id: UUID) -> LectureProgressModel:
        progress = await self.session.scalar(
            select(LectureProgressModel).where(
                LectureProgressModel.student_id == student_id,
                LectureProgressModel.lecture_id == lecture_id,
            )
        )
        if progress is None:
            raise ResourceNotFoundError("Lecture progress not found")
        return progress

    async def list(
        self, student_id: UUID, *, limit: int, cursor: UUID | None
    ) -> list[LectureProgressModel]:
        statement = select(LectureProgressModel).where(
            LectureProgressModel.student_id == student_id
        )
        if cursor is not None:
            cursor_progress = await self.get_by_id(student_id, cursor)
            statement = statement.where(
                before_cursor(
                    LectureProgressModel.updated_at,
                    LectureProgressModel.id,
                    created_at=cursor_progress.updated_at,
                    resource_id=cursor_progress.id,
                )
            )
        result = await self.session.scalars(
            statement.order_by(
                LectureProgressModel.updated_at.desc(), LectureProgressModel.id.desc()
            ).limit(limit)
        )
        return list(result)

    async def get_by_id(self, student_id: UUID, progress_id: UUID) -> LectureProgressModel:
        progress = await self.session.scalar(
            select(LectureProgressModel).where(
                LectureProgressModel.id == progress_id,
                LectureProgressModel.student_id == student_id,
            )
        )
        if progress is None:
            raise ResourceNotFoundError("Lecture progress cursor not found")
        return progress

    async def delete(self, student_id: UUID, lecture_id: UUID) -> None:
        progress = await self.get(student_id, lecture_id)
        await self.session.delete(progress)
        await self.session.commit()

