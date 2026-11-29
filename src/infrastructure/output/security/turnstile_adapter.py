import asyncio
import json
from urllib.request import Request, urlopen

from domain.exception.challenge_verification_exception import (
    ChallengeVerificationFailedError,
    ChallengeVerificationUnavailableError,
)
from domain.spi.challenge_verification_port import ChallengeVerificationPort
from infrastructure.util.constants import (
    TURNSTILE_INVALID_RESPONSE_MESSAGE,
    TURNSTILE_SITEVERIFY_TIMEOUT_SECONDS,
)


class TurnstileAdapter(ChallengeVerificationPort):
    def __init__(
        self, secret: str, siteverify_url: str, action: str, hostname: str = ""
    ):
        self._secret = secret
        self._siteverify_url = siteverify_url
        self._hostname = hostname
        self._action = action

    async def verify(self, token: str | None) -> None:
        if not self._secret:
            raise ChallengeVerificationUnavailableError()
        if not token or not token.strip():
            raise ChallengeVerificationFailedError()

        try:
            result = await asyncio.to_thread(
                self._siteverify, self._siteverify_url, self._secret, token
            )
        except (OSError, ValueError) as error:
            raise ChallengeVerificationUnavailableError() from error

        if (
            result.get("success") is not True
            or result.get("action") != self._action
            or (self._hostname and result.get("hostname") != self._hostname)
        ):
            raise ChallengeVerificationFailedError()

    def _siteverify(self, url: str, secret: str, token: str) -> dict:
        request = Request(
            url,
            data=json.dumps({"secret": secret, "response": token}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=TURNSTILE_SITEVERIFY_TIMEOUT_SECONDS) as response:
            result = json.load(response)
        if not isinstance(result, dict):
            raise ValueError(TURNSTILE_INVALID_RESPONSE_MESSAGE)
        return result
