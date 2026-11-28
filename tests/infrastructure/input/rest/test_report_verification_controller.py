from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from domain.model.report_verification import ReportVerification
from infrastructure.configuration.dependencies import get_report_issue_repository
from infrastructure.input.rest.security.authentication import get_authenticated_user
from main import app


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
