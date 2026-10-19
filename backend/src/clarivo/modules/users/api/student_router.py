from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.db.session import get_db_session
from clarivo.modules.users.api.student_schemas import (
    StudentCreate,
    StudentResponse,
    StudentUpdate,
)
from clarivo.modules.users.infrastructure.student_repository import StudentRepository

router = APIRouter(prefix="/students", tags=["students"])
Session = Annotated[AsyncSession, Depends(get_db_session)]


@router.post(
    "",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a student profile",
    description="Creates a learning profile only; no login or authentication.",
)
async def create_student(payload: StudentCreate, session: Session) -> StudentResponse:
    student = await StudentRepository(session).create(payload.model_dump(mode="json"))
    return StudentResponse.model_validate(student)


@router.get("", response_model=list[StudentResponse], summary="List student profiles")
async def list_students(
    session: Session,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[
        UUID | None,
        Query(description="ID of the last student returned by the previous page."),
    ] = None,
) -> list[StudentResponse]:
    students = await StudentRepository(session).list(limit=limit, cursor=cursor)
    return [StudentResponse.model_validate(student) for student in students]


@router.get(
    "/{student_id}",
    response_model=StudentResponse,
    summary="Get a student profile",
    responses={404: {"description": "Student not found"}},
)
async def get_student(student_id: UUID, session: Session) -> StudentResponse:
    student = await StudentRepository(session).get(student_id)
    return StudentResponse.model_validate(student)


@router.patch(
    "/{student_id}",
    response_model=StudentResponse,
    summary="Update a student profile or learning preferences",
    responses={404: {"description": "Student not found"}},
)
async def update_student(
    student_id: UUID, payload: StudentUpdate, session: Session
) -> StudentResponse:
    student = await StudentRepository(session).update(
        student_id, payload.model_dump(exclude_unset=True, mode="json")
    )
    return StudentResponse.model_validate(student)


@router.delete(
    "/{student_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a student profile",
    responses={404: {"description": "Student not found"}},
)
async def delete_student(student_id: UUID, session: Session) -> Response:
    await StudentRepository(session).delete(student_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

