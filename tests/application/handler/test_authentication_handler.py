from unittest.mock import AsyncMock

import pytest

from application.dto.request.login_request_dto import LoginRequestDto
from application.handler.impl.authentication_handler import AuthenticationHandler
from application.mapper.login_mapper import LoginMapper
from domain.exception.challenge_verification_exception import (
    ChallengeVerificationFailedError,
)
from domain.model.auth_tokens import AuthTokens
from domain.model.login_data import LoginData
from domain.spi.authentication_service_port import AuthenticationServicePort
from domain.spi.challenge_verification_port import ChallengeVerificationPort


@pytest.mark.asyncio
async def test_login_verifies_token_before_checking_credentials():
    verifier = AsyncMock(spec=ChallengeVerificationPort)
    service = AsyncMock(spec=AuthenticationServicePort)

    async def check_credentials(login_data):
        verifier.verify.assert_awaited_once_with("example-token")
        assert login_data == LoginData(username="example", password="example-password")
        return AuthTokens(access_token="access-token", refresh_token="refresh-token")

    service.login.side_effect = check_credentials
    handler = AuthenticationHandler(LoginMapper(), service, verifier)

    response = await handler.login(
        LoginRequestDto(
            username="example",
            password="example-password",
            turnstileToken="example-token",
        )
    )

    assert response.access_token == "access-token"


@pytest.mark.asyncio
async def test_login_does_not_check_credentials_if_verification_fails():
    verifier = AsyncMock(spec=ChallengeVerificationPort)
    verifier.verify.side_effect = ChallengeVerificationFailedError()
    service = AsyncMock(spec=AuthenticationServicePort)
    handler = AuthenticationHandler(LoginMapper(), service, verifier)

    with pytest.raises(ChallengeVerificationFailedError):
        await handler.login(
            LoginRequestDto(username="example", password="example-password")
        )

    verifier.verify.assert_awaited_once_with(None)
    service.login.assert_not_awaited()
