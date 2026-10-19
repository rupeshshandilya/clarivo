from pathlib import Path
from uuid import UUID

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from clarivo.db.base import Base
from clarivo.modules.lectures.application.processing import (
    LectureFrame,
    ProcessedLecture,
    ProgressReporter,
    TranscriptSegment,
)
from clarivo.modules.lectures.infrastructure.models import (
    CourseModel,
    LectureFrameModel,
    LectureModel,
    TranscriptSegmentModel,
)
from clarivo.modules.users.infrastructure.models import TeacherModel
from clarivo.workers.lecture_processing import LectureProcessingWorker


class SuccessfulProcessor:
    async def process(
        self,
        lecture_id: str,
        video_path: Path,
        report_progress: ProgressReporter,
    ) -> ProcessedLecture:
        assert lecture_id
        assert video_path.read_bytes() == b"video"
        report_progress(50)
        return ProcessedLecture(
            duration_seconds=125,
            transcript_segments=(
                TranscriptSegment(0, 0.0, 4.5, "Newton's first law", "en"),
                TranscriptSegment(1, 4.5, 9.0, "describes inertia", "en"),
            ),
            frames=(LectureFrame(0, 0.0, "/processed/frame-000000.jpg"),),
        )


class FailingProcessor:
    async def process(
        self,
        lecture_id: str,
        video_path: Path,
        report_progress: ProgressReporter,
    ) -> ProcessedLecture:
        raise RuntimeError("transcription provider unavailable")


async def seed_queued_lecture(sessions, video_path: Path) -> UUID:
    async with sessions() as session:
        teacher = TeacherModel(
            display_name="Anita Sharma",
            institution_name="North Star School",
            institution_type="school",
        )
        session.add(teacher)
        await session.flush()
        course = CourseModel(
            teacher_id=teacher.id,
            title="Grade 10 Physics",
            subject="Physics",
        )
        session.add(course)
        await session.flush()
        lecture = LectureModel(
            teacher_id=teacher.id,
            course_id=course.id,
            title="Newton's Laws",
            status="queued",
            video_path=str(video_path),
            video_content_type="video/mp4",
            video_size_bytes=video_path.stat().st_size,
        )
        session.add(lecture)
        await session.commit()
        return lecture.id


@pytest.mark.asyncio
async def test_worker_persists_artifacts_and_marks_lecture_ready(tmp_path: Path) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    video_path = tmp_path / "lecture.mp4"
    video_path.write_bytes(b"video")
    lecture_id = await seed_queued_lecture(sessions, video_path)
    worker = LectureProcessingWorker(
        sessions=sessions,
        processor=SuccessfulProcessor(),
        worker_id="test-worker",
        lease_seconds=60,
        max_attempts=3,
    )

    assert await worker.process_one() is True
    assert await worker.process_one() is False

    async with sessions() as session:
        lecture = await session.get(LectureModel, lecture_id)
        transcript_count = await session.scalar(
            select(func.count(TranscriptSegmentModel.id))
        )
        frame_count = await session.scalar(select(func.count(LectureFrameModel.id)))

    assert lecture is not None
    assert lecture.status == "ready"
    assert lecture.duration_seconds == 125
    assert lecture.processing_progress == 100
    assert lecture.processing_attempts == 1
    assert lecture.processing_worker_id is None
    assert transcript_count == 2
    assert frame_count == 1
    await engine.dispose()


@pytest.mark.asyncio
async def test_worker_records_processing_failure(tmp_path: Path) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    video_path = tmp_path / "lecture.mp4"
    video_path.write_bytes(b"video")
    lecture_id = await seed_queued_lecture(sessions, video_path)
    worker = LectureProcessingWorker(
        sessions=sessions,
        processor=FailingProcessor(),
        worker_id="test-worker",
        lease_seconds=60,
        max_attempts=3,
    )

    assert await worker.process_one() is True

    async with sessions() as session:
        lecture = await session.get(LectureModel, lecture_id)

    assert lecture is not None
    assert lecture.status == "failed"
    assert lecture.processing_error == "transcription provider unavailable"
    assert lecture.processing_worker_id is None
    await engine.dispose()
