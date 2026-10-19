from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from clarivo.db.base import Base
from clarivo.shared.time import utc_now


class DoubtModel(Base):
    __tablename__ = "doubts"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    student_id: Mapped[UUID] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True
    )
    lecture_id: Mapped[UUID] = mapped_column(
        ForeignKey("lectures.id", ondelete="CASCADE"), index=True
    )
    parent_doubt_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("doubts.id", ondelete="SET NULL"), index=True
    )
    timestamp_seconds: Mapped[int]
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str | None] = mapped_column(Text)
    answer_error: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    answer_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    answer_lease_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True
    )
    answer_worker_id: Mapped[str | None] = mapped_column(String(200))
    answer_attempts: Mapped[int] = mapped_column(default=0)
    language: Mapped[str] = mapped_column(String(20))
    explanation_style: Mapped[str] = mapped_column(String(32))
    understanding_status: Mapped[str] = mapped_column(
        String(24), default="unreviewed", index=True
    )
    selection_x: Mapped[float | None] = mapped_column(Float)
    selection_y: Mapped[float | None] = mapped_column(Float)
    selection_width: Mapped[float | None] = mapped_column(Float)
    selection_height: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.now(),
        onupdate=utc_now,
    )

    __table_args__ = (
        Index("ix_doubts_student_created_id", student_id, created_at.desc(), id.desc()),
        Index(
            "ix_doubts_student_lecture_created_id",
            student_id,
            lecture_id,
            created_at.desc(),
            id.desc(),
        ),
        Index(
            "ix_doubts_student_understanding_created_id",
            student_id,
            understanding_status,
            created_at.desc(),
            id.desc(),
        ),
        Index("ix_doubts_status_lease", status, answer_lease_expires_at),
    )

