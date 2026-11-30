from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.output.postgresql.database.base import Base


class VisitEntity(Base):
    __tablename__ = "visits"
    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="ck_visits_interval"),
        UniqueConstraint("id", "client_id", name="uq_visits_id_client"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    client_id: Mapped[UUID] = mapped_column(ForeignKey("clients.id"), index=True)
    collector_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    location: Mapped[str] = mapped_column(String(250))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cancelled: Mapped[bool] = mapped_column(default=False, server_default="false")
    calendar_sync_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=func.now(), index=True
    )
