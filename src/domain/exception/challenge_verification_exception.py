from domain.exception.domain_exception import DomainError
from domain.util.constants import (
    CHALLENGE_VERIFICATION_FAILED_ERROR_MESSAGE,
    CHALLENGE_VERIFICATION_UNAVAILABLE_ERROR_MESSAGE,
)


class ChallengeVerificationFailedError(DomainError):
    def __init__(self):
        super().__init__(CHALLENGE_VERIFICATION_FAILED_ERROR_MESSAGE)


class ChallengeVerificationUnavailableError(DomainError):
    def __init__(self):
        super().__init__(CHALLENGE_VERIFICATION_UNAVAILABLE_ERROR_MESSAGE)
