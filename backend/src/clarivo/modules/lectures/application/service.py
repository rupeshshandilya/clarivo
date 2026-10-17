from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile

from clarivo.core.config import Settings
from clarivo.modules.lectures.infrastructure.models import LectureModel
from clarivo.modules.lectures.infrastructure.repository import LectureRepository
from clarivo.shared.exceptions import ResourceConflictError

ALLOWED_VIDEO_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/webm",
    "video/x-matroska",
}
UPLOAD_CHUNK_SIZE = 1024 * 1024


class LectureService:
    def __init__(self, repository: LectureRepository, settings: Settings) -> None:
        self.repository = repository
        self.settings = settings

    async def upload_video(
        self, teacher_id: UUID, lecture_id: UUID, upload: UploadFile
    ) -> LectureModel:
        lecture = await self.repository.get_lecture(teacher_id, lecture_id)
        if upload.content_type not in ALLOWED_VIDEO_TYPES:
            raise ResourceConflictError("Unsupported video content type")

        suffix = Path(upload.filename or "lecture.mp4").suffix.lower() or ".mp4"
        lecture_directory = self.settings.video_storage_path / str(lecture_id)
        lecture_directory.mkdir(parents=True, exist_ok=True)
        destination = lecture_directory / f"{uuid4().hex}{suffix}"
        total_bytes = 0

        try:
            with destination.open("xb") as target:
                while chunk := await upload.read(UPLOAD_CHUNK_SIZE):
                    total_bytes += len(chunk)
                    if total_bytes > self.settings.max_video_upload_bytes:
                        raise ResourceConflictError("Video exceeds the configured upload limit")
                    target.write(chunk)
        except Exception:
            destination.unlink(missing_ok=True)
            raise
        finally:
            await upload.close()

        if lecture.video_path:
            Path(lecture.video_path).unlink(missing_ok=True)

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
            },
        )

    async def delete_course(self, teacher_id: UUID, course_id: UUID) -> None:
        await self.repository.get_course(teacher_id, course_id)
        if await self.repository.count_course_lectures(teacher_id, course_id):
            raise ResourceConflictError("Delete the course lectures before deleting the course")
        await self.repository.delete_course(teacher_id, course_id)

    async def delete_lecture(self, teacher_id: UUID, lecture_id: UUID) -> None:
        lecture = await self.repository.get_lecture(teacher_id, lecture_id)
        await self.repository.delete_lecture(teacher_id, lecture_id)
        if lecture.video_path:
            Path(lecture.video_path).unlink(missing_ok=True)

    async def queue_processing(self, teacher_id: UUID, lecture_id: UUID) -> LectureModel:
        lecture = await self.repository.get_lecture(teacher_id, lecture_id)
        if lecture.video_path is None:
            raise ResourceConflictError("Upload a video before starting processing")
        if lecture.status in {"queued", "processing"}:
            raise ResourceConflictError("Lecture processing is already active")
        return await self.repository.update_lecture(
            teacher_id,
            lecture_id,
            {"status": "queued", "processing_progress": 0, "processing_error": None},
        )

    async def publish(self, teacher_id: UUID, lecture_id: UUID) -> LectureModel:
        lecture = await self.repository.get_lecture(teacher_id, lecture_id)
        if lecture.status not in {"ready", "published"}:
            raise ResourceConflictError("Only a processed lecture can be published")
        return await self.repository.update_lecture(
            teacher_id,
            lecture_id,
            {"status": "published", "published_at": datetime.now(UTC)},
        )

    async def unpublish(self, teacher_id: UUID, lecture_id: UUID) -> LectureModel:
        lecture = await self.repository.get_lecture(teacher_id, lecture_id)
        if lecture.status != "published":
            raise ResourceConflictError("Lecture is not published")
        return await self.repository.update_lecture(
            teacher_id, lecture_id, {"status": "ready", "published_at": None}
        )

