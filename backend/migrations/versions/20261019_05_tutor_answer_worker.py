"""Add durable tutor-answer worker fields.

Revision ID: 20261019_05
Revises: 20261019_04
Create Date: 2026-10-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261019_05"
down_revision: str | None = "20261019_04"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("doubts", sa.Column("answer_error", sa.Text(), nullable=True))
    op.add_column(
        "doubts", sa.Column("answer_started_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "doubts",
        sa.Column("answer_lease_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "doubts", sa.Column("answer_worker_id", sa.String(length=200), nullable=True)
    )
    op.add_column(
        "doubts",
        sa.Column("answer_attempts", sa.Integer(), server_default="0", nullable=False),
    )
    op.create_index(
        "ix_doubts_status_lease", "doubts", ["status", "answer_lease_expires_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_doubts_status_lease", table_name="doubts")
    op.drop_column("doubts", "answer_attempts")
    op.drop_column("doubts", "answer_worker_id")
    op.drop_column("doubts", "answer_lease_expires_at")
    op.drop_column("doubts", "answer_started_at")
    op.drop_column("doubts", "answer_error")
