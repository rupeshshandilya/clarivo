from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.db.session import get_db_session
from clarivo.modules.learning_progress.api.schemas import ProgressResponse, ProgressUpdate
from clarivo.modules.learning_progress.infrastructure.repository import ProgressRepository
from clarivo.modules.lectures.infrastructure.repository import LectureRepository
from clarivo.modules.users.infrastructure.student_repository import StudentRepository

router = APIRouter(prefix="/students/{student_id}/progress", tags=["student progress"])
Session = Annotated[AsyncSession, Depends(get_db_session)]


@router.get("", response_model=list[ProgressResponse], summary="List lecture progress")
async def list_progress(
    student_id: UUID,
    session: Session,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[
        UUID | None,
        Query(description="ID of the last progress record returned by the previous page."),
    ] = None,
) -> list[ProgressResponse]:
    await StudentRepository(session).get(student_id)
    records = await ProgressRepository(session).list(student_id, limit=limit, cursor=cursor)
    return [ProgressResponse.model_validate(record) for record in records]


@router.get(
    "/{lecture_id}",
    response_model=ProgressResponse,
    summary="Get lecture progress",
    responses={404: {"description": "Student or progress record not found"}},
)
async def get_progress(
    student_id: UUID, lecture_id: UUID, session: Session
) -> ProgressResponse:
    await StudentRepository(session).get(student_id)
    progress = await ProgressRepository(session).get(student_id, lecture_id)
    return ProgressResponse.model_validate(progress)


@router.put(
    "/{lecture_id}",
    response_model=ProgressResponse,
    summary="Create or update lecture progress",
    description="Idempotently records playback position and completion state.",
)
async def update_progress(
    student_id: UUID,
    lecture_id: UUID,
    payload: ProgressUpdate,
    session: Session,
) -> ProgressResponse:
    await StudentRepository(session).get(student_id)
    await LectureRepository(session).get_published(lecture_id)
    progress = await ProgressRepository(session).upsert(
        student_id, lecture_id, payload.model_dump()
    )
    return ProgressResponse.model_validate(progress)


@router.delete(
    "/{lecture_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Reset lecture progress",
)
async def reset_progress(student_id: UUID, lecture_id: UUID, session: Session) -> Response:
    await ProgressRepository(session).delete(student_id, lecture_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

