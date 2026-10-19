from collections.abc import Mapping
from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import and_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.modules.lectures.infrastructure.models import LectureModel, TranscriptSegmentModel
from clarivo.modules.tutoring.infrastructure.models import DoubtModel
from clarivo.shared.exceptions import ResourceNotFoundError
from clarivo.shared.pagination import before_cursor
from clarivo.shared.time import utc_now


class DoubtRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, values: Mapping[str, Any]) -> DoubtModel:
        doubt = DoubtModel(**values)
        self.session.add(doubt)
        await self.session.commit()
        await self.session.refresh(doubt)
        return doubt

    async def get(self, student_id: UUID, doubt_id: UUID) -> DoubtModel:
        doubt = await self.session.scalar(
            select(DoubtModel).execution_options(populate_existing=True).where(
                DoubtModel.id == doubt_id, DoubtModel.student_id == student_id
            )
        )
        if doubt is None:
            raise ResourceNotFoundError("Doubt not found")
        return doubt

    async def list(
        self,
        student_id: UUID,
        *,
        lecture_id: UUID | None,
        understanding_status: str | None,
        limit: int,
        cursor: UUID | None,
    ) -> list[DoubtModel]:
        statement = select(DoubtModel).where(DoubtModel.student_id == student_id)
        if lecture_id is not None:
            statement = statement.where(DoubtModel.lecture_id == lecture_id)
        if understanding_status is not None:
            statement = statement.where(
                DoubtModel.understanding_status == understanding_status
            )
        if cursor is not None:
            cursor_doubt = await self.get(student_id, cursor)
            statement = statement.where(
                before_cursor(
                    DoubtModel.created_at,
                    DoubtModel.id,
                    created_at=cursor_doubt.created_at,
                    resource_id=cursor_doubt.id,
                )
            )
        result = await self.session.scalars(
            statement.order_by(DoubtModel.created_at.desc(), DoubtModel.id.desc()).limit(limit)
        )
        return list(result)

    async def update_understanding(
        self, student_id: UUID, doubt_id: UUID, understanding_status: str
    ) -> DoubtModel:
        doubt = await self.get(student_id, doubt_id)
        doubt.understanding_status = understanding_status
        await self.session.commit()
        await self.session.refresh(doubt)
        return doubt

    async def delete(self, student_id: UUID, doubt_id: UUID) -> None:
        doubt = await self.get(student_id, doubt_id)
        await self.session.delete(doubt)
        await self.session.commit()

    async def claim_next(
        self, *, worker_id: str, lease_seconds: int, max_attempts: int
    ) -> DoubtModel | None:
        now = utc_now()
        expired_lease = and_(
            DoubtModel.status == "processing",
            or_(
                DoubtModel.answer_lease_expires_at.is_(None),
                DoubtModel.answer_lease_expires_at < now,
            ),
        )
        await self.session.execute(
            update(DoubtModel)
            .where(expired_lease, DoubtModel.answer_attempts >= max_attempts)
            .values(
                status="failed",
                answer_error="Answering lease expired too many times",
                answer_worker_id=None,
                answer_lease_expires_at=None,
                updated_at=now,
            )
        )
        doubt = await self.session.scalar(
            select(DoubtModel)
            .where(
                or_(
                    DoubtModel.status == "queued",
                    and_(expired_lease, DoubtModel.answer_attempts < max_attempts),
                )
            )
            .order_by(DoubtModel.created_at, DoubtModel.id)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if doubt is None:
            await self.session.commit()
            return None

        doubt.status = "processing"
        doubt.answer_error = None
        doubt.answer_started_at = now
        doubt.answer_worker_id = worker_id
        doubt.answer_lease_expires_at = now + timedelta(seconds=lease_seconds)
        doubt.answer_attempts += 1
        await self.session.commit()
        await self.session.refresh(doubt)
        return doubt

    async def transcript_context(
        self,
        *,
        lecture_id: UUID,
        timestamp_seconds: int,
        past_context_seconds: int,
        future_context_seconds: int,
        max_characters: int,
    ) -> str:
        result = await self.session.scalars(
            select(TranscriptSegmentModel)
            .where(
                TranscriptSegmentModel.lecture_id == lecture_id,
                TranscriptSegmentModel.end_seconds
                > timestamp_seconds - past_context_seconds,
                TranscriptSegmentModel.start_seconds
                <= timestamp_seconds + future_context_seconds,
            )
            .order_by(TranscriptSegmentModel.start_seconds, TranscriptSegmentModel.id)
        )
        parts: list[str] = []
        used_characters = 0
        for segment in result:
            text = segment.text.strip()
            if not text:
                continue
            remaining = max_characters - used_characters
            if remaining <= 0:
                break
            parts.append(text[:remaining])
            used_characters += min(len(text), remaining)
        return "\n".join(parts)

    async def lecture_video_path(self, lecture_id: UUID) -> str | None:
        return await self.session.scalar(
            select(LectureModel.video_path).where(LectureModel.id == lecture_id)
        )

    async def save_partial_answer(
        self, doubt_id: UUID, *, worker_id: str, answer: str
    ) -> bool:
        result = await self.session.execute(
            update(DoubtModel)
            .where(
                DoubtModel.id == doubt_id,
                DoubtModel.status == "processing",
                DoubtModel.answer_worker_id == worker_id,
            )
            .values(answer=answer, updated_at=utc_now())
        )
        await self.session.commit()
        return bool(result.rowcount)

    async def complete(self, doubt_id: UUID, *, worker_id: str, answer: str) -> bool:
        result = await self.session.execute(
            update(DoubtModel)
            .where(
                DoubtModel.id == doubt_id,
                DoubtModel.status == "processing",
                DoubtModel.answer_worker_id == worker_id,
            )
            .values(
                answer=answer,
                answer_error=None,
                status="answered",
                answer_worker_id=None,
                answer_lease_expires_at=None,
                updated_at=utc_now(),
            )
        )
        await self.session.commit()
        return bool(result.rowcount)

    async def fail(self, doubt_id: UUID, *, worker_id: str, error: str) -> bool:
        result = await self.session.execute(
            update(DoubtModel)
            .where(
                DoubtModel.id == doubt_id,
                DoubtModel.status == "processing",
                DoubtModel.answer_worker_id == worker_id,
            )
            .values(
                answer_error=error[:2_000],
                status="failed",
                answer_worker_id=None,
                answer_lease_expires_at=None,
                updated_at=utc_now(),
            )
        )
        await self.session.commit()
        return bool(result.rowcount)

