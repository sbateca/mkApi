from uuid import UUID

from domain.model.report_verification import ReportVerification
from domain.spi.challenge_verification_port import ChallengeVerificationPort
from domain.spi.report_verification_port import ReportVerificationPort


class ReportVerificationUseCase:
    def __init__(
        self,
        verification_port: ReportVerificationPort,
        challenge_verifier: ChallengeVerificationPort | None = None,
    ):
        self.verification_port = verification_port
        self.challenge_verifier = challenge_verifier

    async def verify(self, code: UUID) -> ReportVerification | None:
        return await self.verification_port.get_verification(code)

    async def verify_digest(
        self, digest: str, token: str | None = None
    ) -> ReportVerification | None:
        if self.challenge_verifier is not None:
            await self.challenge_verifier.verify(token)
        return await self.verification_port.get_verification_by_digest(digest)
