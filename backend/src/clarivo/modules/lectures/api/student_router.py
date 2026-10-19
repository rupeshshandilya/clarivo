from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.db.session import get_db_session
from clarivo.modules.lectures.api.schemas import LectureResponse
from clarivo.modules.lectures.api.video_response import local_video_response
from clarivo.modules.lectures.infrastructure.repository import LectureRepository
from clarivo.modules.users.infrastructure.student_repository import StudentRepository

router = APIRouter(prefix="/students/{student_id}/lectures", tags=["student lectures"])
Session = Annotated[AsyncSession, Depends(get_db_session)]


@router.get(
    "",
    response_model=list[LectureResponse],
    summary="Discover published recorded lectures",
    description="Returns only published lectures and supports optional course filtering.",
)
async def list_published_lectures(
    student_id: UUID,
    session: Session,
    course_id: Annotated[UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[
        UUID | None,
        Query(description="ID of the last lecture returned by the previous page."),
    ] = None,
) -> list[LectureResponse]:
    await StudentRepository(session).get(student_id)
    lectures = await LectureRepository(session).list_published(
        course_id=course_id, limit=limit, cursor=cursor
    )
    return [LectureResponse.model_validate(lecture) for lecture in lectures]


@router.get(
    "/{lecture_id}",
    response_model=LectureResponse,
    summary="Get a published recorded lecture",
    responses={404: {"description": "Student or published lecture not found"}},
)
async def get_published_lecture(
    student_id: UUID, lecture_id: UUID, session: Session
) -> LectureResponse:
    await StudentRepository(session).get(student_id)
    lecture = await LectureRepository(session).get_published(lecture_id)
    return LectureResponse.model_validate(lecture)


@router.get(
    "/{lecture_id}/video",
    response_class=FileResponse,
    summary="Stream a published lecture video",
    description=(
        "Streams the published recording with byte-range support for seeking and resume playback."
    ),
    responses={
        200: {
            "description": "Published lecture video",
            "content": {"video/mp4": {}},
        },
        404: {"description": "Student, published lecture, or video file not found"},
    },
)
async def stream_published_lecture_video(
    student_id: UUID, lecture_id: UUID, session: Session
) -> FileResponse:
    await StudentRepository(session).get(student_id)
    lecture = await LectureRepository(session).get_published(lecture_id)
    return await local_video_response(lecture)

