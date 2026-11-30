from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from domain.model.visit import Visit
from domain.usecase.visit_use_case import VisitUseCase
from domain.util.constants import CalendarSyncStatus
from infrastructure.configuration.dependencies import get_visit_usecase
from main import app


@pytest.mark.parametrize("valid_interval", [True, False])
async def test_schedule_visit_persists_only_a_valid_interval(
    monkeypatch, valid_interval
):
    repository = AsyncMock()

    async def persist(schedule):
        return Visit(
            uuid4(), schedule, "Client", "Collector", False, CalendarSyncStatus.PENDING
        )

    repository.create_visit.side_effect = persist
    monkeypatch.setitem(
        app.dependency_overrides, get_visit_usecase, lambda: VisitUseCase(repository)
    )
    starts_at = datetime(2026, 12, 2, 13, tzinfo=UTC)
    ends_at = starts_at + timedelta(hours=1) if valid_interval else starts_at
    body = {
        "clientId": str(uuid4()),
        "collectorId": str(uuid4()),
        "location": "Collection point",
        "startsAt": starts_at.isoformat(),
        "endsAt": ends_at.isoformat(),
    }
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/visits", json=body)

    if valid_interval:
        assert response.status_code == 201
        assert response.json()["calendarSyncStatus"] == "pending"
        assert response.json()["clientId"] == body["clientId"]
        assert response.json()["collectorId"] == body["collectorId"]
        assert response.json()["location"] == body["location"]
        assert response.json()["clientName"] == "Client"
        assert response.json()["collectorName"] == "Collector"
        repository.create_visit.assert_awaited_once()
    else:
        assert response.status_code == 400
        repository.create_visit.assert_not_called()
