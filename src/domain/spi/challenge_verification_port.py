from abc import ABC, abstractmethod


class ChallengeVerificationPort(ABC):
    @abstractmethod
    async def verify(self, token: str | None) -> None:
        """Verify a challenge token or raise a challenge verification error."""
