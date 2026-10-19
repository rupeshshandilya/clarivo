from datetime import timedelta
from uuid import UUID

from sqlalchemy import and_, delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.modules.lectures.application.processing import ProcessedLecture
from clarivo.modules.lectures.infrastructure.models import (
    LectureFrameModel,
    LectureModel,
    TranscriptSegmentModel,
)
from clarivo.shared.time import utc_now


class LectureProcessingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def claim_next(
        self, *, worker_id: str, lease_seconds: int, max_attempts: int
    ) -> LectureModel | None:
        now = utc_now()
        expired_lease = and_(
            LectureModel.status == "processing",
            or_(
                LectureModel.processing_lease_expires_at.is_(None),
                LectureModel.processing_lease_expires_at < now,
            ),
        )
        await self.session.execute(
            update(LectureModel)
            .where(expired_lease, LectureModel.processing_attempts >= max_attempts)
            .values(
                status="failed",
                processing_error="Processing lease expired too many times",
                processing_worker_id=None,
                processing_lease_expires_at=None,
                updated_at=now,
            )
        )

        lecture = await self.session.scalar(
            select(LectureModel)
            .where(
                or_(
                    LectureModel.status == "queued",
                    and_(expired_lease, LectureModel.processing_attempts < max_attempts),
                )
            )
            .order_by(LectureModel.created_at, LectureModel.id)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if lecture is None:
            await self.session.commit()
            return None

        lecture.status = "processing"
        lecture.processing_progress = 1
        lecture.processing_error = None
        lecture.processing_started_at = now
        lecture.processing_worker_id = worker_id
        lecture.processing_lease_expires_at = now + timedelta(seconds=lease_seconds)
        lecture.processing_attempts += 1
        await self.session.commit()
        await self.session.refresh(lecture)
        return lecture

    async def renew_lease(
        self, lecture_id: UUID, *, worker_id: str, lease_seconds: int
    ) -> bool:
        now = utc_now()
        result = await self.session.execute(
            update(LectureModel)
            .where(
                LectureModel.id == lecture_id,
                LectureModel.status == "processing",
                LectureModel.processing_worker_id == worker_id,
                LectureModel.processing_lease_expires_at >= now,
            )
            .values(
                processing_lease_expires_at=now + timedelta(seconds=lease_seconds),
                updated_at=now,
            )
        )
        await self.session.commit()
        return bool(result.rowcount)

    async def update_progress(
        self, lecture_id: UUID, *, worker_id: str, progress: int
    ) -> bool:
        result = await self.session.execute(
            update(LectureModel)
            .where(
                LectureModel.id == lecture_id,
                LectureModel.status == "processing",
                LectureModel.processing_worker_id == worker_id,
            )
            .values(processing_progress=max(1, min(progress, 99)), updated_at=utc_now())
        )
        await self.session.commit()
        return bool(result.rowcount)

    async def complete(
        self, lecture_id: UUID, *, worker_id: str, result: ProcessedLecture
    ) -> bool:
        lecture = await self._get_owned_processing_lecture(lecture_id, worker_id)
        if lecture is None:
            await self.session.rollback()
            return False

        await self.session.execute(
            delete(TranscriptSegmentModel).where(
                TranscriptSegmentModel.lecture_id == lecture_id
            )
        )
        await self.session.execute(
            delete(LectureFrameModel).where(LectureFrameModel.lecture_id == lecture_id)
        )
        self.session.add_all(
            TranscriptSegmentModel(
                lecture_id=lecture_id,
                segment_index=segment.index,
                start_seconds=segment.start_seconds,
                end_seconds=segment.end_seconds,
                text=segment.text,
                language=segment.language,
            )
            for segment in result.transcript_segments
        )
        self.session.add_all(
            LectureFrameModel(
                lecture_id=lecture_id,
                frame_index=frame.index,
                timestamp_seconds=frame.timestamp_seconds,
                image_path=frame.image_path,
            )
            for frame in result.frames
        )
        lecture.duration_seconds = result.duration_seconds
        lecture.status = "ready"
        lecture.processing_progress = 100
        lecture.processing_error = None
        lecture.processing_worker_id = None
        lecture.processing_lease_expires_at = None
        await self.session.commit()
        return True

    async def fail(self, lecture_id: UUID, *, worker_id: str, error: str) -> bool:
        result = await self.session.execute(
            update(LectureModel)
            .where(
                LectureModel.id == lecture_id,
                LectureModel.status == "processing",
                LectureModel.processing_worker_id == worker_id,
            )
            .values(
                status="failed",
                processing_error=error[:2000],
                processing_worker_id=None,
                processing_lease_expires_at=None,
                updated_at=utc_now(),
            )
        )
        await self.session.commit()
        return bool(result.rowcount)

    async def _get_owned_processing_lecture(
        self, lecture_id: UUID, worker_id: str
    ) -> LectureModel | None:
        return await self.session.scalar(
            select(LectureModel)
            .where(
                LectureModel.id == lecture_id,
                LectureModel.status == "processing",
                LectureModel.processing_worker_id == worker_id,
            )
            .with_for_update()
        )
