from asyncio import to_thread
from hashlib import sha256

from domain.exception.report_exception import ReportPdfUnavailableError
from domain.model.report import Report
from domain.spi.report_pdf_port import ReportPdfPort
from infrastructure.output.pdf.report_pdf import render_report_pdf
from infrastructure.output.postgresql.repository.report_issue_repository import (
    ReportIssueRepository,
)
from infrastructure.output.storage.s3_report_pdf_storage import S3ReportPdfStorage


class ReportPdfAdapter(ReportPdfPort):
    def __init__(
        self,
        storage: S3ReportPdfStorage,
        issues: ReportIssueRepository,
        verification_base_url: str,
    ):
        self.storage = storage
        self.issues = issues
        self.verification_base_url = verification_base_url.rstrip("/")

    async def get_or_create(self, report: Report) -> bytes:
        # Hold one issuance lock until the PDF and its digest have been recorded.
        try:
            issue = await self.issues.get_current_for_update(report)
            code = str(issue.code)
            key = f"reports/issued/{code}.pdf"
            if issue.sha256 is not None:
                digest = issue.sha256
                await self.issues.session.commit()
                pdf = await to_thread(self.storage.read, key)
                if sha256(pdf).hexdigest() != digest:
                    raise ReportPdfUnavailableError()
                return pdf

            url = f"{self.verification_base_url}/verify/reports/{code}"
            pdf = await to_thread(
                self.storage.get_or_create,
                key,
                lambda: render_report_pdf(issue.snapshot, url, code),
            )
            await self.issues.mark_issued(issue, sha256(pdf).hexdigest())
            return pdf
        except Exception:
            await self.issues.session.rollback()
            raise
