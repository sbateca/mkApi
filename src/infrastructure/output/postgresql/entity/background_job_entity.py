from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.output.postgresql.database.base import Base


class BackgroundJobEntity(Base):
    __tablename__ = "background_jobs"
    __table_args__ = (
        Index("ix_background_jobs_kind_available_at", "kind", "available_at"),
    )

    kind: Mapped[str] = mapped_column(String(80), primary_key=True)
    subject_id: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[int] = mapped_column(default=1)
    available_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
