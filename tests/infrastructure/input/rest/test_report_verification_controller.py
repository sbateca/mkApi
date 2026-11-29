import json
from datetime import UTC, datetime
from io import BytesIO
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr

from domain.model.report_verification import ReportVerification
from infrastructure.configuration.dependencies import get_report_issue_repository
from infrastructure.configuration.settings import Settings, get_settings
from infrastructure.input.rest.security.authentication import get_authenticated_user
from infrastructure.output.security import turnstile_adapter
from main import app


@pytest.fixture(autouse=True)
def verification_settings(monkeypatch):
    settings = Settings(
        database_url="postgresql+asyncpg://localhost/test",
        jwt_secret_key="test-only-secret-for-authentication",
    )
    monkeypatch.setitem(app.dependency_overrides, get_settings, lambda: settings)
    return settings


@pytest.mark.parametrize("is_current", [True, False])
async def test_public_verification_exposes_digest_but_not_lab_results(
    is_current, monkeypatch
):
    async def reject_authentication():
        raise AssertionError("Verification should not depend on authentication")

    issue = ReportVerification(
        report_number="<A-123>",
        issued_at=datetime(2026, 11, 27, tzinfo=UTC),
        sha256="a" * 64,
        version=2,
        is_current=is_current,
    )
    issues = AsyncMock()
    issues.get_verification.side_effect = [issue, None]
    monkeypatch.setitem(
        app.dependency_overrides, get_report_issue_repository, lambda: issues
    )
    monkeypatch.setitem(
        app.dependency_overrides, get_authenticated_user, reject_authentication
    )

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(f"/verify/reports/{uuid4()}")
        unknown = await client.get(f"/verify/reports/{uuid4()}")

    assert response.status_code == 200
    assert unknown.status_code == 404
    assert response.headers["cache-control"] == "no-store"
    assert "&lt;A-123&gt;" in response.text
    assert "Resultados" not in response.text
    assert ("Vigente" if is_current else "Sustituido") in response.text
    assert f'data-sha256="{issue.sha256}"' in response.text
    assert 'crypto.subtle.digest("SHA-256"' in response.text


async def test_verification_by_file_hash_is_public_and_rejects_unknown_files(
    monkeypatch,
):
    original = "a" * 64
    altered = "b" * 64
    issues = AsyncMock()
    issues.get_verification_by_digest.side_effect = [
        ReportVerification(
            report_number="FE-123",
            version=1,
            issued_at=datetime(2026, 11, 27, tzinfo=UTC),
            sha256=original,
            is_current=True,
        ),
        None,
    ]
    monkeypatch.setitem(
        app.dependency_overrides, get_report_issue_repository, lambda: issues
    )

    async def reject_authentication():
        raise AssertionError("File verification should not depend on authentication")

    monkeypatch.setitem(
        app.dependency_overrides, get_authenticated_user, reject_authentication
    )
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        home = await client.get("/verify/reports")
        valid = await client.get(f"/verify/reports/hash/{original}")
        unknown = await client.get(f"/verify/reports/hash/{altered}")
        malformed = await client.get("/verify/reports/hash/invalid")

    assert home.status_code == valid.status_code == 200
    assert 'data-lookup-url="/verify/reports/hash/"' in home.text
    assert "El archivo coincide con un PDF emitido" in valid.text
    assert "FE-123" in valid.text
    assert unknown.status_code == 404
    assert "no coincide" in unknown.text
    assert malformed.status_code == 422
    assert [
        call.args[0] for call in issues.get_verification_by_digest.await_args_list
    ] == [
        original,
        altered,
    ]


async def test_turnstile_protects_hash_lookup_and_preserves_public_qr(
    monkeypatch,
    verification_settings,
):
    verification_settings.report_verification_turnstile_required = True
    verification_settings.report_verification_turnstile_site_key = "public-site-key"
    verification_settings.report_verification_turnstile_secret_key = SecretStr(
        "private-key"
    )
    verification_settings.report_verification_turnstile_hostname = "localhost"

    digest = "a" * 64
    issue = ReportVerification(
        report_number="<FE-123>",
        version=1,
        issued_at=datetime(2026, 11, 27, tzinfo=UTC),
        sha256=digest,
        is_current=True,
    )
    issues = AsyncMock()
    issues.get_verification.return_value = issue
    issues.get_verification_by_digest.return_value = issue
    monkeypatch.setitem(
        app.dependency_overrides, get_report_issue_repository, lambda: issues
    )

<<<<<<< HEAD
<<<<<<< HEAD
=======
>>>>>>> a5fe961 ([MK] Fixing tests)
    def verify_request(request, *, timeout):
        assert request.full_url == str(verification_settings.turnstile_siteverify_url)
        assert request.get_method() == "POST"
        payload = json.loads(request.data)
        assert payload["secret"] == "private-key"
        result = {
<<<<<<< HEAD
            "success": True,
            "action": "verify_report"
            if payload["response"] == "valid-token"
            else "login",
            "hostname": "localhost",
        }
        return BytesIO(json.dumps(result).encode())

    siteverify = Mock(side_effect=verify_request)
    monkeypatch.setattr(turnstile_adapter, "urlopen", siteverify)
=======
    def siteverify(url, secret, token):
        assert secret == "private-key"
        return {
=======
>>>>>>> a5fe961 ([MK] Fixing tests)
            "success": True,
            "action": "verify_report"
            if payload["response"] == "valid-token"
            else "login",
            "hostname": "localhost",
        }
        return BytesIO(json.dumps(result).encode())

<<<<<<< HEAD
    monkeypatch.setattr(turnstile_adapter, "_siteverify", siteverify)
>>>>>>> 39540eb ([MK] Adding turnstile check)
=======
    siteverify = Mock(side_effect=verify_request)
    monkeypatch.setattr(turnstile_adapter, "urlopen", siteverify)
>>>>>>> a5fe961 ([MK] Fixing tests)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        path = f"/verify/reports/hash/{digest}"
        home = await client.get("/verify/reports")
        qr = await client.get(f"/verify/reports/{uuid4()}")
        assert home.status_code == qr.status_code == 200
        assert 'data-action="verify_report"' in home.text
        assert 'data-sitekey="public-site-key"' in home.text
        assert "private-key" not in home.text
        assert 'id="report-challenge"' not in qr.text

        assert (await client.get(path)).status_code == 400
        assert (await client.post(path, json={})).status_code == 400
        assert (
            await client.post(path, json={"turnstileToken": "login-token"})
        ).status_code == 400
        issues.get_verification_by_digest.assert_not_awaited()

        valid = await client.post(path, json={"turnstileToken": "valid-token"})
        assert valid.status_code == 200
        assert valid.json()["report"]["reportNumber"] == "<FE-123>"
        issues.get_verification_by_digest.assert_awaited_once_with(digest)

        verification_settings.report_verification_turnstile_secret_key = None
        issues.get_verification_by_digest.reset_mock()
        assert (await client.get(path)).status_code == 503
        assert (
            await client.post(path, json={"turnstileToken": "valid-token"})
        ).status_code == 503
        issues.get_verification_by_digest.assert_not_awaited()
<<<<<<< HEAD
<<<<<<< HEAD
        assert siteverify.call_count == 2
=======
>>>>>>> 39540eb ([MK] Adding turnstile check)
=======
        assert siteverify.call_count == 2
>>>>>>> a5fe961 ([MK] Fixing tests)
