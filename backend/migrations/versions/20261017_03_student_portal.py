"""Create optimized student portal tables.

Revision ID: 20261017_03
Revises: 20261017_02
Create Date: 2026-10-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261017_03"
down_revision: str | None = "20261017_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def timestamp_columns() -> list[sa.Column]:
    return [
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    ]


def upgrade() -> None:
    op.create_index(
        "ix_lectures_status_created_id",
        "lectures",
        ["status", sa.text("created_at DESC"), sa.text("id DESC")],
    )
    op.create_table(
        "students",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("display_name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("institution_name", sa.String(length=200), nullable=True),
        sa.Column("education_level", sa.String(length=120), nullable=True),
        sa.Column("preferred_language", sa.String(length=20), nullable=False),
        sa.Column("explanation_style", sa.String(length=32), nullable=False),
        *timestamp_columns(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_students")),
        sa.UniqueConstraint("email", name=op.f("uq_students_email")),
    )
    op.create_index(
        "ix_students_created_at_id",
        "students",
        [sa.text("created_at DESC"), sa.text("id DESC")],
    )
    op.create_table(
        "lecture_progress",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("lecture_id", sa.Uuid(), nullable=False),
        sa.Column("position_seconds", sa.Integer(), nullable=False),
        sa.Column("watched_seconds", sa.Integer(), nullable=False),
        sa.Column("completed", sa.Boolean(), nullable=False),
        sa.Column(
            "last_watched_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["lecture_id"],
            ["lectures.id"],
            name=op.f("fk_lecture_progress_lecture_id_lectures"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name=op.f("fk_lecture_progress_student_id_students"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lecture_progress")),
        sa.UniqueConstraint(
            "student_id", "lecture_id", name="uq_progress_student_lecture"
        ),
    )
    op.create_index(
        op.f("ix_lecture_progress_lecture_id"), "lecture_progress", ["lecture_id"]
    )
    op.create_index(
        op.f("ix_lecture_progress_student_id"), "lecture_progress", ["student_id"]
    )
    op.create_index(
        "ix_progress_student_updated_id",
        "lecture_progress",
        ["student_id", sa.text("updated_at DESC"), sa.text("id DESC")],
    )
    op.create_table(
        "doubts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("lecture_id", sa.Uuid(), nullable=False),
        sa.Column("parent_doubt_id", sa.Uuid(), nullable=True),
        sa.Column("timestamp_seconds", sa.Integer(), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("language", sa.String(length=20), nullable=False),
        sa.Column("explanation_style", sa.String(length=32), nullable=False),
        sa.Column("understanding_status", sa.String(length=24), nullable=False),
        sa.Column("selection_x", sa.Float(), nullable=True),
        sa.Column("selection_y", sa.Float(), nullable=True),
        sa.Column("selection_width", sa.Float(), nullable=True),
        sa.Column("selection_height", sa.Float(), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["lecture_id"],
            ["lectures.id"],
            name=op.f("fk_doubts_lecture_id_lectures"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["parent_doubt_id"],
            ["doubts.id"],
            name=op.f("fk_doubts_parent_doubt_id_doubts"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name=op.f("fk_doubts_student_id_students"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_doubts")),
    )
    op.create_index(op.f("ix_doubts_lecture_id"), "doubts", ["lecture_id"])
    op.create_index(op.f("ix_doubts_parent_doubt_id"), "doubts", ["parent_doubt_id"])
    op.create_index(op.f("ix_doubts_status"), "doubts", ["status"])
    op.create_index(op.f("ix_doubts_student_id"), "doubts", ["student_id"])
    op.create_index(
        op.f("ix_doubts_understanding_status"), "doubts", ["understanding_status"]
    )
    op.create_index(
        "ix_doubts_student_created_id",
        "doubts",
        ["student_id", sa.text("created_at DESC"), sa.text("id DESC")],
    )
    op.create_index(
        "ix_doubts_student_lecture_created_id",
        "doubts",
        [
            "student_id",
            "lecture_id",
            sa.text("created_at DESC"),
            sa.text("id DESC"),
        ],
    )
    op.create_index(
        "ix_doubts_student_understanding_created_id",
        "doubts",
        [
            "student_id",
            "understanding_status",
            sa.text("created_at DESC"),
            sa.text("id DESC"),
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_doubts_student_understanding_created_id", table_name="doubts")
    op.drop_index("ix_doubts_student_lecture_created_id", table_name="doubts")
    op.drop_index("ix_doubts_student_created_id", table_name="doubts")
    op.drop_index(op.f("ix_doubts_understanding_status"), table_name="doubts")
    op.drop_index(op.f("ix_doubts_student_id"), table_name="doubts")
    op.drop_index(op.f("ix_doubts_status"), table_name="doubts")
    op.drop_index(op.f("ix_doubts_parent_doubt_id"), table_name="doubts")
    op.drop_index(op.f("ix_doubts_lecture_id"), table_name="doubts")
    op.drop_table("doubts")
    op.drop_index("ix_progress_student_updated_id", table_name="lecture_progress")
    op.drop_index(op.f("ix_lecture_progress_student_id"), table_name="lecture_progress")
    op.drop_index(op.f("ix_lecture_progress_lecture_id"), table_name="lecture_progress")
    op.drop_table("lecture_progress")
    op.drop_index("ix_students_created_at_id", table_name="students")
    op.drop_table("students")
    op.drop_index("ix_lectures_status_created_id", table_name="lectures")

