"""Add durable lecture processing leases and generated artifacts.

Revision ID: 20261019_04
Revises: 20261017_03
Create Date: 2026-10-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261019_04"
down_revision: str | None = "20261017_03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "lectures",
        sa.Column("processing_started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "lectures",
        sa.Column("processing_lease_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "lectures", sa.Column("processing_worker_id", sa.String(length=200), nullable=True)
    )
    op.add_column(
        "lectures",
        sa.Column(
            "processing_attempts", sa.Integer(), server_default="0", nullable=False
        ),
    )
    op.create_index(
        op.f("ix_lectures_processing_lease_expires_at"),
        "lectures",
        ["processing_lease_expires_at"],
    )

    op.create_table(
        "transcript_segments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("lecture_id", sa.Uuid(), nullable=False),
        sa.Column("segment_index", sa.Integer(), nullable=False),
        sa.Column("start_seconds", sa.Float(), nullable=False),
        sa.Column("end_seconds", sa.Float(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("language", sa.String(length=20), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["lecture_id"],
            ["lectures.id"],
            name=op.f("fk_transcript_segments_lecture_id_lectures"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_transcript_segments")),
    )
    op.create_index(
        op.f("ix_transcript_segments_lecture_id"),
        "transcript_segments",
        ["lecture_id"],
    )
    op.create_index(
        "ix_transcript_segments_lecture_start",
        "transcript_segments",
        ["lecture_id", "start_seconds"],
    )
    op.create_index(
        "uq_transcript_segments_lecture_index",
        "transcript_segments",
        ["lecture_id", "segment_index"],
        unique=True,
    )

    op.create_table(
        "lecture_frames",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("lecture_id", sa.Uuid(), nullable=False),
        sa.Column("frame_index", sa.Integer(), nullable=False),
        sa.Column("timestamp_seconds", sa.Float(), nullable=False),
        sa.Column("image_path", sa.String(length=1000), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["lecture_id"],
            ["lectures.id"],
            name=op.f("fk_lecture_frames_lecture_id_lectures"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lecture_frames")),
    )
    op.create_index(
        op.f("ix_lecture_frames_lecture_id"), "lecture_frames", ["lecture_id"]
    )
    op.create_index(
        "ix_lecture_frames_lecture_timestamp",
        "lecture_frames",
        ["lecture_id", "timestamp_seconds"],
    )
    op.create_index(
        "uq_lecture_frames_lecture_index",
        "lecture_frames",
        ["lecture_id", "frame_index"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_lecture_frames_lecture_index", table_name="lecture_frames")
    op.drop_index("ix_lecture_frames_lecture_timestamp", table_name="lecture_frames")
    op.drop_index(op.f("ix_lecture_frames_lecture_id"), table_name="lecture_frames")
    op.drop_table("lecture_frames")
    op.drop_index(
        "uq_transcript_segments_lecture_index", table_name="transcript_segments"
    )
    op.drop_index(
        "ix_transcript_segments_lecture_start", table_name="transcript_segments"
    )
    op.drop_index(
        op.f("ix_transcript_segments_lecture_id"), table_name="transcript_segments"
    )
    op.drop_table("transcript_segments")
    op.drop_index(
        op.f("ix_lectures_processing_lease_expires_at"), table_name="lectures"
    )
    op.drop_column("lectures", "processing_attempts")
    op.drop_column("lectures", "processing_worker_id")
    op.drop_column("lectures", "processing_lease_expires_at")
    op.drop_column("lectures", "processing_started_at")
