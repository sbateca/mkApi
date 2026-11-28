from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from domain.model.report import Report
from domain.model.report_verification import ReportVerification
from infrastructure.output.pdf.report_pdf_snapshot import snapshot_report
from infrastructure.output.postgresql.entity.report_issue_entity import (
    ReportIssueEntity,
)


class ReportIssueRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_current_for_update(self, report: Report) -> ReportIssueEntity:
        statement = (
            select(ReportIssueEntity)
            .where(ReportIssueEntity.report_id == report.id)
            .order_by(ReportIssueEntity.version.desc())
            .limit(1)
            .with_for_update()
        )
        result = await self.session.execute(statement)
        issue = result.scalar_one_or_none()
        if issue is not None:
            return issue

        # Reports approved before this feature have no historical snapshot.
        await self.session.execute(
            insert(ReportIssueEntity)
            .values(
                code=uuid4(),
                report_id=report.id,
                version=1,
                snapshot=snapshot_report(report),
            )
            .on_conflict_do_nothing(index_elements=["report_id", "version"])
        )
        # Keep the code stable even if S3 or the following transaction fails.
        await self.session.commit()
        result = await self.session.execute(statement)
        return result.scalar_one()

    async def mark_issued(self, issue: ReportIssueEntity, sha256: str) -> None:
        issue.sha256 = sha256
        issue.issued_at = datetime.now(UTC)
        await self.session.commit()

    async def get_verification(self, code: UUID) -> ReportVerification | None:
        return await self._get_verification(ReportIssueEntity.code == code)

    async def get_verification_by_digest(
        self, digest: str
    ) -> ReportVerification | None:
        return await self._get_verification(ReportIssueEntity.sha256 == digest)

    async def _get_verification(
        self, condition: ColumnElement[bool]
    ) -> ReportVerification | None:
        result = await self.session.execute(
            select(ReportIssueEntity).where(
                condition,
                ReportIssueEntity.issued_at.is_not(None),
            )
        )
        issue = result.scalar_one_or_none()
        if issue is None or issue.sha256 is None or issue.issued_at is None:
            return None
        latest = await self.session.scalar(
            select(func.max(ReportIssueEntity.version)).where(
                ReportIssueEntity.report_id == issue.report_id,
                ReportIssueEntity.issued_at.is_not(None),
            )
        )
        return ReportVerification(
            report_number=issue.snapshot["report_number"],
            version=issue.version,
            issued_at=issue.issued_at,
            sha256=issue.sha256,
            is_current=issue.version == latest,
        )
