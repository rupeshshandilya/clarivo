import asyncio
import json
from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.db.session import get_db_session
from clarivo.modules.lectures.infrastructure.repository import LectureRepository
from clarivo.modules.tutoring.api.schemas import (
    DoubtCreate,
    DoubtResponse,
    FollowUpCreate,
    SuggestedQuestionsResponse,
    UnderstandingStatus,
    UnderstandingUpdate,
)
from clarivo.modules.tutoring.infrastructure.repository import DoubtRepository
from clarivo.modules.users.infrastructure.student_repository import StudentRepository
from clarivo.shared.exceptions import ResourceConflictError

router = APIRouter(prefix="/students/{student_id}", tags=["student tutoring"])
Session = Annotated[AsyncSession, Depends(get_db_session)]


@router.post(
    "/doubts",
    response_model=DoubtResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ask and automatically save a contextual doubt",
    description=(
        "Stores the question, lecture timestamp, optional normalized frame selection, language, "
        "and explanation style. The AI worker will populate the answer asynchronously."
    ),
)
async def create_doubt(
    student_id: UUID, payload: DoubtCreate, session: Session
) -> DoubtResponse:
    student = await StudentRepository(session).get(student_id)
    await LectureRepository(session).get_published(payload.lecture_id)
    repository = DoubtRepository(session)
    if payload.parent_doubt_id is not None:
        parent = await repository.get(student_id, payload.parent_doubt_id)
        if parent.lecture_id != payload.lecture_id:
            raise ResourceConflictError("Follow-up doubt must use the same lecture")

    values = payload.model_dump(mode="python")
    values["student_id"] = student_id
    values["language"] = values["language"] or student.preferred_language
    values["explanation_style"] = (
        values["explanation_style"] or student.explanation_style
    )
    doubt = await repository.create(values)
    return DoubtResponse.model_validate(doubt)


@router.get(
    "/doubts",
    response_model=list[DoubtResponse],
    summary="List automatically saved doubt history",
)
async def list_doubts(
    student_id: UUID,
    session: Session,
    lecture_id: Annotated[UUID | None, Query()] = None,
    understanding_status: Annotated[UnderstandingStatus | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[
        UUID | None,
        Query(description="ID of the last doubt returned by the previous page."),
    ] = None,
) -> list[DoubtResponse]:
    await StudentRepository(session).get(student_id)
    doubts = await DoubtRepository(session).list(
        student_id,
        lecture_id=lecture_id,
        understanding_status=understanding_status,
        limit=limit,
        cursor=cursor,
    )
    return [DoubtResponse.model_validate(doubt) for doubt in doubts]


@router.get(
    "/doubts/{doubt_id}",
    response_model=DoubtResponse,
    summary="Get a saved doubt",
    responses={404: {"description": "Student or doubt not found"}},
)
async def get_doubt(student_id: UUID, doubt_id: UUID, session: Session) -> DoubtResponse:
    doubt = await DoubtRepository(session).get(student_id, doubt_id)
    return DoubtResponse.model_validate(doubt)


@router.get(
    "/doubts/{doubt_id}/stream",
    summary="Stream a tutor answer as it is generated",
    description=(
        "Emits Server-Sent Event `doubt` messages while the tutor worker writes the answer. "
        "Reconnect with the same doubt ID after a network interruption."
    ),
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def stream_doubt(
    student_id: UUID, doubt_id: UUID, session: Session
) -> StreamingResponse:
    async def events() -> AsyncIterator[str]:
        """Yield changed doubt snapshots and release the database connection between polls.

        Returns SSE-formatted strings until the worker marks the doubt answered or failed.
        Rolling back the read-only transaction after each snapshot prevents every connected
        student from holding one pool connection for the lifetime of the stream.
        """
        last_payload: str | None = None
        while True:
            doubt = await DoubtRepository(session).get(student_id, doubt_id)
            payload = DoubtResponse.model_validate(doubt).model_dump(mode="json")
            is_terminal = doubt.status in {"answered", "failed"}
            await session.rollback()
            serialized = json.dumps(payload, separators=(",", ":"))
            if serialized != last_payload:
                yield f"event: doubt\ndata: {serialized}\n\n"
                last_payload = serialized
            if is_terminal:
                return
            await asyncio.sleep(0.5)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post(
    "/doubts/{doubt_id}/follow-ups",
    response_model=DoubtResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ask a follow-up doubt",
)
async def create_follow_up(
    student_id: UUID,
    doubt_id: UUID,
    payload: FollowUpCreate,
    session: Session,
) -> DoubtResponse:
    student = await StudentRepository(session).get(student_id)
    repository = DoubtRepository(session)
    parent = await repository.get(student_id, doubt_id)
    values = payload.model_dump(mode="json")
    values.update(
        {
            "student_id": student_id,
            "lecture_id": parent.lecture_id,
            "parent_doubt_id": parent.id,
            "timestamp_seconds": parent.timestamp_seconds,
            "language": values["language"] or student.preferred_language,
            "explanation_style": (
                values["explanation_style"] or student.explanation_style
            ),
        }
    )
    doubt = await repository.create(values)
    return DoubtResponse.model_validate(doubt)


@router.patch(
    "/doubts/{doubt_id}/understanding",
    response_model=DoubtResponse,
    summary="Mark doubt understanding status",
)
async def update_understanding(
    student_id: UUID,
    doubt_id: UUID,
    payload: UnderstandingUpdate,
    session: Session,
) -> DoubtResponse:
    doubt = await DoubtRepository(session).update_understanding(
        student_id, doubt_id, payload.understanding_status
    )
    return DoubtResponse.model_validate(doubt)


@router.delete(
    "/doubts/{doubt_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a saved doubt",
)
async def delete_doubt(student_id: UUID, doubt_id: UUID, session: Session) -> Response:
    await DoubtRepository(session).delete(student_id, doubt_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/revision",
    response_model=list[DoubtResponse],
    summary="List doubts marked for revision",
)
async def list_revision_doubts(
    student_id: UUID,
    session: Session,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[
        UUID | None,
        Query(description="ID of the last doubt returned by the previous page."),
    ] = None,
) -> list[DoubtResponse]:
    await StudentRepository(session).get(student_id)
    doubts = await DoubtRepository(session).list(
        student_id,
        lecture_id=None,
        understanding_status=UnderstandingStatus.NEEDS_REVISION,
        limit=limit,
        cursor=cursor,
    )
    return [DoubtResponse.model_validate(doubt) for doubt in doubts]


@router.get(
    "/lectures/{lecture_id}/suggested-questions",
    response_model=SuggestedQuestionsResponse,
    summary="Get suggested questions for a lecture moment",
    description="Returns an empty contract until the AI suggestion worker is implemented.",
)
async def get_suggested_questions(
    student_id: UUID,
    lecture_id: UUID,
    session: Session,
    timestamp_seconds: Annotated[int, Query(ge=0)],
) -> SuggestedQuestionsResponse:
    await StudentRepository(session).get(student_id)
    await LectureRepository(session).get_published(lecture_id)
    return SuggestedQuestionsResponse(questions=[])

