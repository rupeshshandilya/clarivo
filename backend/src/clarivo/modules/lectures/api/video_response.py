import stat
from pathlib import Path

from anyio import to_thread
from fastapi.responses import FileResponse

from clarivo.modules.lectures.infrastructure.models import LectureModel
from clarivo.shared.exceptions import ResourceNotFoundError


async def local_video_response(lecture: LectureModel) -> FileResponse:
    """Return a local lecture video response with browser-compatible byte ranges."""
    if lecture.video_path is None:
        raise ResourceNotFoundError("Lecture video not found")

    video_path = Path(lecture.video_path)
    try:
        video_stat = await to_thread.run_sync(video_path.stat)
    except OSError as error:
        raise ResourceNotFoundError("Lecture video not found") from error
    if not stat.S_ISREG(video_stat.st_mode):
        raise ResourceNotFoundError("Lecture video not found")

    return FileResponse(
        video_path,
        media_type=lecture.video_content_type or "application/octet-stream",
        filename=lecture.original_filename or video_path.name,
        content_disposition_type="inline",
        stat_result=video_stat,
    )
