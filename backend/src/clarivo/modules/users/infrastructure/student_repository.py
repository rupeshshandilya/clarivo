from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.modules.users.infrastructure.models import StudentModel
from clarivo.shared.exceptions import ResourceConflictError, ResourceNotFoundError
from clarivo.shared.pagination import before_cursor


class StudentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, values: Mapping[str, Any]) -> StudentModel:
        student = StudentModel(**values)
        self.session.add(student)
        await self._commit()
        await self.session.refresh(student)
        return student

    async def list(self, *, limit: int, cursor: UUID | None) -> list[StudentModel]:
        statement = select(StudentModel)
        if cursor is not None:
            cursor_student = await self.get(cursor)
            statement = statement.where(
                before_cursor(
                    StudentModel.created_at,
                    StudentModel.id,
                    created_at=cursor_student.created_at,
                    resource_id=cursor_student.id,
                )
            )
        result = await self.session.scalars(
            statement.order_by(StudentModel.created_at.desc(), StudentModel.id.desc()).limit(limit)
        )
        return list(result)

    async def get(self, student_id: UUID) -> StudentModel:
        student = await self.session.get(StudentModel, student_id)
        if student is None:
            raise ResourceNotFoundError("Student not found")
        return student

    async def update(self, student_id: UUID, values: Mapping[str, Any]) -> StudentModel:
        student = await self.get(student_id)
        for field, value in values.items():
            setattr(student, field, value)
        await self._commit()
        await self.session.refresh(student)
        return student

    async def delete(self, student_id: UUID) -> None:
        student = await self.get(student_id)
        await self.session.delete(student)
        await self._commit()

    async def _commit(self) -> None:
        try:
            await self.session.commit()
        except IntegrityError as error:
            await self.session.rollback()
            raise ResourceConflictError("A student with this email already exists") from error

