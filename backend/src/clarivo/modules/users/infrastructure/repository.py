from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.modules.users.infrastructure.models import TeacherModel
from clarivo.shared.exceptions import ResourceConflictError, ResourceNotFoundError
from clarivo.shared.pagination import before_cursor


class TeacherRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, values: Mapping[str, Any]) -> TeacherModel:
        teacher = TeacherModel(**values)
        self.session.add(teacher)
        await self._commit()
        await self.session.refresh(teacher)
        return teacher

    async def list(self, *, limit: int, cursor: UUID | None) -> list[TeacherModel]:
        statement = select(TeacherModel)
        if cursor is not None:
            cursor_teacher = await self.get(cursor)
            statement = statement.where(
                before_cursor(
                    TeacherModel.created_at,
                    TeacherModel.id,
                    created_at=cursor_teacher.created_at,
                    resource_id=cursor_teacher.id,
                )
            )
        result = await self.session.scalars(
            statement.order_by(TeacherModel.created_at.desc(), TeacherModel.id.desc()).limit(limit)
        )
        return list(result)

    async def get(self, teacher_id: UUID) -> TeacherModel:
        teacher = await self.session.get(TeacherModel, teacher_id)
        if teacher is None:
            raise ResourceNotFoundError("Teacher not found")
        return teacher

    async def update(self, teacher_id: UUID, values: Mapping[str, Any]) -> TeacherModel:
        teacher = await self.get(teacher_id)
        for field, value in values.items():
            setattr(teacher, field, value)
        await self._commit()
        await self.session.refresh(teacher)
        return teacher

    async def delete(self, teacher_id: UUID) -> None:
        teacher = await self.get(teacher_id)
        await self.session.delete(teacher)
        await self._commit()

    async def _commit(self) -> None:
        try:
            await self.session.commit()
        except IntegrityError as error:
            await self.session.rollback()
            raise ResourceConflictError("A teacher with this email already exists") from error

