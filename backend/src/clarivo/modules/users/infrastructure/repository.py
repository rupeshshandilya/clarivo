from collections.abc import Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from clarivo.modules.users.infrastructure.models import TeacherModel
from clarivo.shared.exceptions import ResourceNotFoundError


class TeacherRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, values: Mapping[str, Any]) -> TeacherModel:
        teacher = TeacherModel(**values)
        self.session.add(teacher)
        await self.session.commit()
        await self.session.refresh(teacher)
        return teacher

    async def list(self, *, offset: int, limit: int) -> list[TeacherModel]:
        result = await self.session.scalars(
            select(TeacherModel).order_by(TeacherModel.created_at.desc()).offset(offset).limit(limit)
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
        await self.session.commit()
        await self.session.refresh(teacher)
        return teacher

    async def delete(self, teacher_id: UUID) -> None:
        teacher = await self.get(teacher_id)
        await self.session.delete(teacher)
        await self.session.commit()

