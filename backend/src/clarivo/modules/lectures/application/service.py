import shutil
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from uuid import UUID, uuid4

from anyio import open_file, to_thread
from fastapi import UploadFile

from clarivo.core.config import Settings
from clarivo.modules.lectures.infrastructure.models import LectureModel
from clarivo.modules.lectures.infrastructure.repository import LectureRepository
from clarivo.shared.exceptions import ResourceConflictError, ResourceNotFoundError

ALLOWED_VIDEO_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/webm",
    "video/x-matroska",
}
UPLOAD_CHUNK_SIZE = 1024 * 1024


async def remove_file(path: Path) -> None:
    """Remove one file off the event loop and return successfully when it is absent."""
    await to_thread.run_sync(partial(path.unlink, missing_ok=True))


class LectureService:
    def __init__(self, repository: LectureRepository, settings: Settings) -> None:
        self.repository = repository
        self.settings = settings

    async def upload_video(
        self, teacher_id: UUID, lecture_id: UUID, upload: UploadFile
    ) -> LectureModel:
        """Stream a bounded upload to disk and return the updated lecture metadata."""
        lecture = await self.repository.get_lecture(teacher_id, lecture_id)
        if upload.content_type not in ALLOWED_VIDEO_TYPES:
            raise ResourceConflictError("Unsupported video content type")

        suffix = Path(upload.filename or "lecture.mp4").suffix.lower() or ".mp4"
        lecture_directory = (self.settings.video_storage_path / str(lecture_id)).resolve()
        await to_thread.run_sync(partial(lecture_directory.mkdir, parents=True, exist_ok=True))
        destination = lecture_directory / f"{uuid4().hex}{suffix}"
        total_bytes = 0

        try:
            async with await open_file(destination, "xb") as target:
                while chunk := await upload.read(UPLOAD_CHUNK_SIZE):
                    total_bytes += len(chunk)
                    if total_bytes > self.settings.max_video_upload_bytes:
                        raise ResourceConflictError("Video exceeds the configured upload limit")
                    await target.write(chunk)
        except Exception:
            await remove_file(destination)
            raise
        finally:
            await upload.close()

        if lecture.video_path:
            await remove_file(Path(lecture.video_path))

        return await self.repository.update_lecture(
            teacher_id,
            lecture_id,
            {
                "video_path": str(destination),
                "original_filename": upload.filename,
                "video_content_type": upload.content_type,
                "video_size_bytes": total_bytes,
                "status": "uploaded",
                "processing_progress": 0,
                "processing_error": None,
                "processing_started_at": None,
                "processing_lease_expires_at": None,
                "processing_worker_id": None,
                "processing_attempts": 0,
            },
        )

    async def delete_course(self, teacher_id: UUID, course_id: UUID) -> None:
        await self.repository.get_course(teacher_id, course_id)
        if await self.repository.count_course_lectures(teacher_id, course_id):
            raise ResourceConflictError("Delete the course lectures before deleting the course")
        await self.repository.delete_course(teacher_id, course_id)

    async def delete_lecture(self, teacher_id: UUID, lecture_id: UUID) -> None:
        lecture = await self.repository.get_lecture(teacher_id, lecture_id)
        video_path = lecture.video_path
        await self.repository.delete_lecture(teacher_id, lecture_id)
        await self._remove_media(lecture_id, video_path)

    async def delete_video(self, teacher_id: UUID, lecture_id: UUID) -> LectureModel:
        """Remove inactive lecture media and return the lecture reset to draft state."""
        lecture = await self.repository.get_lecture(teacher_id, lecture_id, for_update=True)
        if lecture.video_path is None:
            raise ResourceNotFoundError("Lecture video not found")
        if lecture.status in {"queued", "processing"}:
            raise ResourceConflictError("Wait for processing to finish before deleting the video")

        video_path = lecture.video_path
        lecture = await self.repository.clear_video(lecture)
        await self._remove_media(lecture_id, video_path)
        return lecture

    async def _remove_media(self, lecture_id: UUID, video_path: str | None) -> None:
        if video_path:
            await remove_file(Path(video_path))
        processed_directory = self.settings.processed_storage_path / str(lecture_id)
        await to_thread.run_sync(partial(shutil.rmtree, processed_directory, ignore_errors=True))

    async def queue_processing(self, teacher_id: UUID, lecture_id: UUID) -> LectureModel:
        """Queue an uploaded lecture and return its reset processing state."""
        lecture = await self.repository.get_lecture(teacher_id, lecture_id)
        if lecture.video_path is None:
            raise ResourceConflictError("Upload a video before starting processing")
        if lecture.status in {"queued", "processing"}:
            raise ResourceConflictError("Lecture processing is already active")
        return await self.repository.update_lecture(
            teacher_id,
            lecture_id,
            {
                "status": "queued",
                "processing_progress": 0,
                "processing_error": None,
                "processing_started_at": None,
                "processing_lease_expires_at": None,
                "processing_worker_id": None,
                "processing_attempts": 0,
            },
        )

    async def publish(self, teacher_id: UUID, lecture_id: UUID) -> LectureModel:
        """Publish a ready lecture and return its updated metadata."""
        lecture = await self.repository.get_lecture(teacher_id, lecture_id)
        if lecture.status not in {"ready", "published"}:
            raise ResourceConflictError("Only a processed lecture can be published")
        return await self.repository.update_lecture(
            teacher_id,
            lecture_id,
            {"status": "published", "published_at": datetime.now(UTC)},
        )

    async def unpublish(self, teacher_id: UUID, lecture_id: UUID) -> LectureModel:
        """Return a published lecture to ready state and return its metadata."""
        lecture = await self.repository.get_lecture(teacher_id, lecture_id)
        if lecture.status != "published":
            raise ResourceConflictError("Lecture is not published")
        return await self.repository.update_lecture(
            teacher_id, lecture_id, {"status": "ready", "published_at": None}
        )

