import math
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.core.config import Settings, get_settings
from clarivo.db.session import get_db_session
from clarivo.modules.lectures.api.schemas import (
    CourseCreate,
    CourseResponse,
    CourseUpdate,
    LectureCreate,
    LectureResponse,
    LectureUpdate,
    ProcessingStatusResponse,
    TranscriptResponse,
    TranscriptSegmentResponse,
    TranscriptSegmentUpdate,
)
from clarivo.modules.lectures.api.video_response import local_video_response
from clarivo.modules.lectures.application.service import LectureService
from clarivo.modules.lectures.infrastructure.repository import LectureRepository
from clarivo.modules.users.infrastructure.repository import TeacherRepository

router = APIRouter(prefix="/teachers/{teacher_id}", tags=["teacher lectures"])
Session = Annotated[AsyncSession, Depends(get_db_session)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def build_service(session: AsyncSession, settings: Settings) -> LectureService:
    return LectureService(LectureRepository(session), settings)


@router.post(
    "/courses",
    response_model=CourseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a course",
    description="Creates a subject-agnostic course owned by the teacher.",
)
async def create_course(
    teacher_id: UUID, payload: CourseCreate, session: Session
) -> CourseResponse:
    await TeacherRepository(session).get(teacher_id)
    course = await LectureRepository(session).create_course(
        teacher_id, payload.model_dump(mode="json")
    )
    return CourseResponse.model_validate(course)


@router.get("/courses", response_model=list[CourseResponse], summary="List courses")
async def list_courses(
    teacher_id: UUID,
    session: Session,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[
        UUID | None,
        Query(description="ID of the last course returned by the previous page."),
    ] = None,
) -> list[CourseResponse]:
    await TeacherRepository(session).get(teacher_id)
    courses = await LectureRepository(session).list_courses(
        teacher_id, limit=limit, cursor=cursor
    )
    return [CourseResponse.model_validate(course) for course in courses]


@router.get(
    "/courses/{course_id}",
    response_model=CourseResponse,
    summary="Get a course",
    responses={404: {"description": "Teacher or course not found"}},
)
async def get_course(teacher_id: UUID, course_id: UUID, session: Session) -> CourseResponse:
    course = await LectureRepository(session).get_course(teacher_id, course_id)
    return CourseResponse.model_validate(course)


@router.patch(
    "/courses/{course_id}",
    response_model=CourseResponse,
    summary="Update a course",
    responses={404: {"description": "Teacher or course not found"}},
)
async def update_course(
    teacher_id: UUID, course_id: UUID, payload: CourseUpdate, session: Session
) -> CourseResponse:
    course = await LectureRepository(session).update_course(
        teacher_id, course_id, payload.model_dump(exclude_unset=True, mode="json")
    )
    return CourseResponse.model_validate(course)


@router.delete(
    "/courses/{course_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an empty course",
    responses={
        404: {"description": "Teacher or course not found"},
        409: {"description": "Course still contains lectures"},
    },
)
async def delete_course(
    teacher_id: UUID, course_id: UUID, session: Session, settings: AppSettings
) -> Response:
    await build_service(session, settings).delete_course(teacher_id, course_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/lectures",
    response_model=LectureResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create recorded lecture metadata",
    description="Creates a draft lecture. Upload its video in a separate request.",
)
async def create_lecture(
    teacher_id: UUID, payload: LectureCreate, session: Session
) -> LectureResponse:
    repository = LectureRepository(session)
    await repository.get_course(teacher_id, payload.course_id)
    values = payload.model_dump(exclude={"course_id"}, mode="json")
    lecture = await repository.create_lecture(teacher_id, payload.course_id, values)
    return LectureResponse.model_validate(lecture)


@router.get(
    "/lectures",
    response_model=list[LectureResponse],
    summary="List recorded lectures",
    description="Optionally filter results by a teacher-owned course ID.",
)
async def list_lectures(
    teacher_id: UUID,
    session: Session,
    course_id: Annotated[UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[
        UUID | None,
        Query(description="ID of the last lecture returned by the previous page."),
    ] = None,
) -> list[LectureResponse]:
    await TeacherRepository(session).get(teacher_id)
    lectures = await LectureRepository(session).list_lectures(
        teacher_id, course_id=course_id, limit=limit, cursor=cursor
    )
    return [LectureResponse.model_validate(lecture) for lecture in lectures]


@router.get(
    "/lectures/{lecture_id}",
    response_model=LectureResponse,
    summary="Get recorded lecture details",
    responses={404: {"description": "Teacher or lecture not found"}},
)
async def get_lecture(teacher_id: UUID, lecture_id: UUID, session: Session) -> LectureResponse:
    lecture = await LectureRepository(session).get_lecture(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)


@router.get(
    "/lectures/{lecture_id}/transcript",
    response_model=TranscriptResponse,
    summary="Review an owned lecture transcript",
    description="Returns timestamped transcript segments in stable segment-index order.",
)
async def list_transcript_segments(
    teacher_id: UUID,
    lecture_id: UUID,
    session: Session,
    after_segment_index: Annotated[int | None, Query(ge=0)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> TranscriptResponse:
    segments = await LectureRepository(session).list_transcript_segments(
        teacher_id,
        lecture_id,
        after_segment_index=after_segment_index,
        limit=limit,
    )
    return TranscriptResponse(
        segments=[TranscriptSegmentResponse.model_validate(segment) for segment in segments],
        next_segment_index=segments[-1].segment_index if len(segments) == limit else None,
    )


@router.patch(
    "/lectures/{lecture_id}/transcript/{segment_id}",
    response_model=TranscriptSegmentResponse,
    summary="Correct a transcript segment",
    description="Updates one timestamped segment of a teacher-owned lecture.",
)
async def update_transcript_segment(
    teacher_id: UUID,
    lecture_id: UUID,
    segment_id: UUID,
    payload: TranscriptSegmentUpdate,
    session: Session,
) -> TranscriptSegmentResponse:
    segment = await LectureRepository(session).update_transcript_segment(
        teacher_id, lecture_id, segment_id, payload.text
    )
    return TranscriptSegmentResponse.model_validate(segment)


@router.patch(
    "/lectures/{lecture_id}",
    response_model=LectureResponse,
    summary="Update recorded lecture metadata",
    responses={404: {"description": "Teacher or lecture not found"}},
)
async def update_lecture(
    teacher_id: UUID, lecture_id: UUID, payload: LectureUpdate, session: Session
) -> LectureResponse:
    lecture = await LectureRepository(session).update_lecture(
        teacher_id, lecture_id, payload.model_dump(exclude_unset=True, mode="json")
    )
    return LectureResponse.model_validate(lecture)


@router.delete(
    "/lectures/{lecture_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a recorded lecture",
    description="Deletes lecture metadata and its locally stored video file.",
    responses={404: {"description": "Teacher or lecture not found"}},
)
async def delete_lecture(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> Response:
    await build_service(session, settings).delete_lecture(teacher_id, lecture_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put(
    "/lectures/{lecture_id}/video",
    response_model=LectureResponse,
    summary="Upload or replace a recorded lecture video",
    description=(
        "Streams an MP4, QuickTime, WebM, or Matroska file to local storage in 1 MiB chunks."
    ),
    responses={
        404: {"description": "Teacher or lecture not found"},
        409: {"description": "Unsupported media type or upload exceeds configured limit"},
    },
)
async def upload_lecture_video(
    teacher_id: UUID,
    lecture_id: UUID,
    session: Session,
    settings: AppSettings,
    video: Annotated[UploadFile, File(description="Recorded lecture video")],
) -> LectureResponse:
    lecture = await build_service(session, settings).upload_video(teacher_id, lecture_id, video)
    return LectureResponse.model_validate(lecture)


@router.get(
    "/lectures/{lecture_id}/video",
    response_class=FileResponse,
    summary="Preview an owned lecture video",
    description="Streams the teacher-owned recording with byte-range support in any state.",
    responses={
        200: {
            "description": "Teacher-owned lecture video",
            "content": {"video/mp4": {}},
        },
        404: {"description": "Teacher, lecture, or video file not found"},
    },
)
async def preview_lecture_video(
    teacher_id: UUID, lecture_id: UUID, session: Session
) -> FileResponse:
    lecture = await LectureRepository(session).get_lecture(teacher_id, lecture_id)
    return await local_video_response(lecture)


@router.delete(
    "/lectures/{lecture_id}/video",
    response_model=LectureResponse,
    summary="Delete a recorded lecture video",
    description=(
        "Removes the stored recording with its transcript and keyframes, unpublishes the "
        "lecture, and returns it to the draft state so a new video can be uploaded."
    ),
    responses={
        404: {"description": "Teacher, lecture, or video not found"},
        409: {"description": "Lecture is queued or currently being processed"},
    },
)
async def delete_lecture_video(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> LectureResponse:
    lecture = await build_service(session, settings).delete_video(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)


@router.post(
    "/lectures/{lecture_id}/process",
    response_model=LectureResponse,
    summary="Queue lecture processing",
    description="Moves an uploaded lecture into the queued state for a background worker.",
    responses={409: {"description": "Video missing or processing already active"}},
)
async def queue_lecture_processing(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> LectureResponse:
    lecture = await build_service(session, settings).queue_processing(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)


@router.post(
    "/lectures/{lecture_id}/reprocess",
    response_model=LectureResponse,
    summary="Queue lecture reprocessing",
    description="Queues a completed or failed lecture for another processing attempt.",
    responses={409: {"description": "Video missing or processing already active"}},
)
async def reprocess_lecture(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> LectureResponse:
    lecture = await build_service(session, settings).queue_processing(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)


@router.get(
    "/lectures/{lecture_id}/processing-status",
    response_model=ProcessingStatusResponse,
    summary="Get lecture processing status",
)
async def get_processing_status(
    teacher_id: UUID, lecture_id: UUID, session: Session
) -> ProcessingStatusResponse:
    lecture = await LectureRepository(session).get_lecture(teacher_id, lecture_id)
    estimated_remaining_seconds = None
    if lecture.processing_started_at is not None and lecture.processing_progress >= 5:
        started_at = lecture.processing_started_at
        if started_at.tzinfo is None:
            started_at = started_at.replace(tzinfo=UTC)
        elapsed_seconds = max(0, (datetime.now(UTC) - started_at).total_seconds())
        estimated_remaining_seconds = math.ceil(
            (elapsed_seconds / lecture.processing_progress)
            * (100 - lecture.processing_progress)
        )
    return ProcessingStatusResponse(
        lecture_id=lecture.id,
        status=lecture.status,
        progress=lecture.processing_progress,
        error=lecture.processing_error,
        started_at=lecture.processing_started_at,
        estimated_remaining_seconds=estimated_remaining_seconds,
    )


@router.post(
    "/lectures/{lecture_id}/publish",
    response_model=LectureResponse,
    summary="Publish a processed lecture",
    responses={409: {"description": "Lecture has not reached the ready state"}},
)
async def publish_lecture(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> LectureResponse:
    lecture = await build_service(session, settings).publish(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)


@router.post(
    "/lectures/{lecture_id}/unpublish",
    response_model=LectureResponse,
    summary="Unpublish a lecture",
    responses={409: {"description": "Lecture is not currently published"}},
)
async def unpublish_lecture(
    teacher_id: UUID, lecture_id: UUID, session: Session, settings: AppSettings
) -> LectureResponse:
    lecture = await build_service(session, settings).unpublish(teacher_id, lecture_id)
    return LectureResponse.model_validate(lecture)

