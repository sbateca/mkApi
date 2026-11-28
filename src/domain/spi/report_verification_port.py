from typing import Protocol
from uuid import UUID

from domain.model.report_verification import ReportVerification


class ReportVerificationPort(Protocol):
    async def get_verification(self, code: UUID) -> ReportVerification | None: ...

    async def get_verification_by_digest(
        self, digest: str
    ) -> ReportVerification | None: ...
