from uuid import UUID

from domain.model.report_verification import ReportVerification
from domain.spi.report_verification_port import ReportVerificationPort


class ReportVerificationUseCase:
    def __init__(self, verification_port: ReportVerificationPort):
        self.verification_port = verification_port

    async def verify(self, code: UUID) -> ReportVerification | None:
        return await self.verification_port.get_verification(code)

    async def verify_digest(self, digest: str) -> ReportVerification | None:
        return await self.verification_port.get_verification_by_digest(digest)
