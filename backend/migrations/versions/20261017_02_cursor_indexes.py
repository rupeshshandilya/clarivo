"""Add indexes for cursor-paginated teacher APIs.

Revision ID: 20261017_02
Revises: 20261017_01
Create Date: 2026-10-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261017_02"
down_revision: str | None = "20261017_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_teachers_created_at_id",
        "teachers",
        [sa.text("created_at DESC"), sa.text("id DESC")],
    )
    op.create_index(
        "ix_courses_teacher_created_id",
        "courses",
        ["teacher_id", sa.text("created_at DESC"), sa.text("id DESC")],
    )
    op.create_index(
        "ix_lectures_teacher_created_id",
        "lectures",
        ["teacher_id", sa.text("created_at DESC"), sa.text("id DESC")],
    )
    op.create_index(
        "ix_lectures_teacher_course_created_id",
        "lectures",
        ["teacher_id", "course_id", sa.text("created_at DESC"), sa.text("id DESC")],
    )


def downgrade() -> None:
    op.drop_index("ix_lectures_teacher_course_created_id", table_name="lectures")
    op.drop_index("ix_lectures_teacher_created_id", table_name="lectures")
    op.drop_index("ix_courses_teacher_created_id", table_name="courses")
    op.drop_index("ix_teachers_created_at_id", table_name="teachers")

