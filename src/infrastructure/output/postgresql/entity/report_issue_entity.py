from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.output.postgresql.database.base import Base


class ReportIssueEntity(Base):
    __tablename__ = "report_issues"
    __table_args__ = (
        UniqueConstraint("report_id", "version", name="uq_report_issue_version"),
    )

    code: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    report_id: Mapped[UUID] = mapped_column(ForeignKey("reports.id"), nullable=False)
    version: Mapped[int] = mapped_column(nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    sha256: Mapped[str | None] = mapped_column(String(64), index=True, unique=True)
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
