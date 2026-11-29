import json
from io import BytesIO
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from application.dto.response.login_response_dto import LoginResponseDto
from application.dto.response.user_response_dto import UserResponseDto
from domain.exception.authentication_exception import AuthenticationError
from domain.model.auth_tokens import AuthTokens
from domain.model.auth_tokens import AuthTokens
from domain.util.constants import UserRole
from infrastructure.configuration import dependencies
from infrastructure.configuration import dependencies
from infrastructure.configuration.dependencies import (
    get_authentication_handler,
    get_authentication_use_case,
    get_authentication_use_case,
    get_jwt_adapter,
    get_user_handler,
)
from infrastructure.configuration.settings import Settings
from infrastructure.configuration.settings import Settings
from infrastructure.input.rest.security.authentication import get_authenticated_user
from infrastructure.output.security import turnstile_adapter
from infrastructure.output.security import turnstile_adapter
from infrastructure.output.security.jwt_adapter import JwtAdapter
from main import app


@pytest.mark.asyncio
async def test_me_returns_current_user_profile():
    app.dependency_overrides.pop(get_authenticated_user, None)
    user_id = uuid4()
    adapter = JwtAdapter("test-secret-key-with-at-least-32-characters", "HS256", 900)
    handler = AsyncMock()
    handler.get_user.return_value = UserResponseDto(
        id=user_id,
        name="Test User",
        username="test",
        email="test@example.com",
        roles=[],
        client_id=None,
    )
    app.dependency_overrides[get_jwt_adapter] = lambda: adapter
    app.dependency_overrides[get_user_handler] = lambda: handler
    try:
        token = adapter.create_token(user_id, [UserRole.ADMIN])
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get(
                "/auth/me", headers={"Authorization": f"Bearer {token}"}
            )
        assert response.status_code == 200
        assert response.json() == {
            "id": str(user_id),
            "name": "Test User",
            "username": "test",
            "email": "test@example.com",
            "roles": [],
            "client_id": None,
        }
        assert handler.get_user.await_args.args[0].user_id == str(user_id)
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
@pytest.mark.parametrize("authorization", [None, "Bearer invalid"])
async def test_me_requires_valid_access_token(authorization):
    app.dependency_overrides.pop(get_authenticated_user, None)
    adapter = JwtAdapter("test-secret-key-with-at-least-32-characters", "HS256", 900)
    handler = AsyncMock()
    app.dependency_overrides[get_jwt_adapter] = lambda: adapter
    app.dependency_overrides[get_user_handler] = lambda: handler
    try:
        headers = {"Authorization": authorization} if authorization else {}
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/auth/me", headers=headers)
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        handler.get_user.assert_not_awaited()
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_login_delegates_to_handler():
    handler = AsyncMock()
    handler.login.return_value = LoginResponseDto(
        access_token="access-token", refresh_token="refresh-token"
    )
    app.dependency_overrides[get_authentication_handler] = lambda: handler

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/auth/login",
                json={"username": "admin", "password": "secret"},
            )

        assert response.status_code == 200
        assert response.json() == {
            "access_token": "access-token",
            "refresh_token": "refresh-token",
            "token_type": "bearer",
        }
        handler.login.assert_awaited_once()
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_login_returns_unauthorized_for_invalid_credentials():
    handler = AsyncMock()
    handler.login.side_effect = AuthenticationError()
    app.dependency_overrides[get_authentication_handler] = lambda: handler

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/auth/login",
                json={"username": "admin", "password": "wrong"},
            )

        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        assert response.json()["type"] == "AUTHENTICATION_FAILED"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_refresh_rotates_refresh_token():
    handler = AsyncMock()
    handler.refresh.return_value = LoginResponseDto(
        access_token="new-access-token", refresh_token="new-refresh-token"
    )
    app.dependency_overrides[get_authentication_handler] = lambda: handler

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/auth/refresh", json={"refresh_token": "refresh-token"}
            )

        assert response.status_code == 200
        assert response.json()["access_token"] == "new-access-token"
        handler.refresh.assert_awaited_once()
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_logout_revokes_refresh_token():
    handler = AsyncMock()
    app.dependency_overrides[get_authentication_handler] = lambda: handler

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/auth/logout", json={"refresh_token": "refresh-token"}
            )

        assert response.status_code == 204
        handler.logout.assert_awaited_once()
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("token", "result", "status_code"),
    [
        (None, {}, 400),
        ("test-token", {"success": False}, 400),
        ("test-token", {"success": True, "action": "other"}, 400),
        (
            "test-token",
            {"success": True, "action": "login", "hostname": "wrong.example.com"},
            400,
        ),
        (
            "test-token",
            {"success": True, "action": "login", "hostname": "workspace.example.com"},
            200,
        ),
    ],
)
async def test_turnstile_validates_before_authentication(
    monkeypatch, token, result, status_code
):
    siteverify_url = "https://verification.example.com/siteverify"
    monkeypatch.setenv("TURNSTILE_SITEVERIFY_URL", siteverify_url)
    settings = Settings(
        database_url="postgresql+asyncpg://localhost/test",
        jwt_secret_key="test-only-secret-for-authentication",
        turnstile_secret_key="test-key",
        turnstile_hostname="workspace.example.com",
    )
    monkeypatch.setattr(dependencies, "get_settings", lambda: settings)

    def verify_request(request, *, timeout):
        assert request.full_url == siteverify_url
        assert request.get_method() == "POST"
        assert json.loads(request.data) == {"secret": "test-key", "response": token}
        return BytesIO(json.dumps(result).encode())

    siteverify = Mock(side_effect=verify_request)
    monkeypatch.setattr(turnstile_adapter, "urlopen", siteverify)
    service = AsyncMock()
    service.login.return_value = AuthTokens(
        access_token="access-token", refresh_token="refresh-token"
    )
    app.dependency_overrides[get_authentication_use_case] = lambda: service
    payload = {"username": "admin", "password": "secret"}
    if token is not None:
        payload["turnstileToken"] = token

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post("/auth/login", json=payload)

        assert response.status_code == status_code
        if token is None:
            siteverify.assert_not_called()
        else:
            assert siteverify.call_count == 1
        if status_code == 200:
            service.login.assert_awaited_once()
        else:
            service.login.assert_not_awaited()
    finally:
        app.dependency_overrides.clear()
