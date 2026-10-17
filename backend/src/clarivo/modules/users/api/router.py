from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.db.session import get_db_session
from clarivo.modules.users.api.schemas import TeacherCreate, TeacherResponse, TeacherUpdate
from clarivo.modules.users.infrastructure.repository import TeacherRepository

router = APIRouter(prefix="/teachers", tags=["teachers"])
Session = Annotated[AsyncSession, Depends(get_db_session)]


@router.post("", response_model=TeacherResponse, status_code=status.HTTP_201_CREATED)
async def create_teacher(payload: TeacherCreate, session: Session) -> TeacherResponse:
    teacher = await TeacherRepository(session).create(payload.model_dump(mode="json"))
    return TeacherResponse.model_validate(teacher)


@router.get("", response_model=list[TeacherResponse])
async def list_teachers(
    session: Session,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[TeacherResponse]:
    teachers = await TeacherRepository(session).list(offset=offset, limit=limit)
    return [TeacherResponse.model_validate(teacher) for teacher in teachers]


@router.get("/{teacher_id}", response_model=TeacherResponse)
async def get_teacher(teacher_id: UUID, session: Session) -> TeacherResponse:
    teacher = await TeacherRepository(session).get(teacher_id)
    return TeacherResponse.model_validate(teacher)


@router.patch("/{teacher_id}", response_model=TeacherResponse)
async def update_teacher(
    teacher_id: UUID, payload: TeacherUpdate, session: Session
) -> TeacherResponse:
    teacher = await TeacherRepository(session).update(
        teacher_id, payload.model_dump(exclude_unset=True, mode="json")
    )
    return TeacherResponse.model_validate(teacher)


@router.delete("/{teacher_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_teacher(teacher_id: UUID, session: Session) -> Response:
    await TeacherRepository(session).delete(teacher_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

