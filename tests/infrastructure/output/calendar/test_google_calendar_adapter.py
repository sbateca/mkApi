from dataclasses import replace
from datetime import UTC, datetime, timedelta
from io import BytesIO
from unittest.mock import Mock
from uuid import uuid4

import pytest

from domain.model.visit import Visit, VisitSchedule
from domain.spi.visit_ports import CalendarSyncError
from domain.util.constants import CalendarSyncStatus
from infrastructure.output.calendar import google_calendar_adapter
from infrastructure.output.calendar.google_calendar_adapter import GoogleCalendarAdapter


@pytest.fixture
def calendar():
    return GoogleCalendarAdapter(
        "shared@calendar",
        "client",
        "secret",
        "token",
        "https://app.test",
        token_url="https://oauth.test/token",
        calendar_url="https://calendar.test/calendars/",
    )


async def test_google_event_keeps_the_visit_id_when_rescheduled_or_cancelled(
    monkeypatch, calendar
):
    starts_at = datetime(2026, 12, 2, 13, tzinfo=UTC)
    schedule = VisitSchedule(
        uuid4(), uuid4(), "Collection point", starts_at, starts_at + timedelta(hours=1)
    )
    visit = Visit(
        uuid4(), schedule, "Client", "Collector", False, CalendarSyncStatus.PENDING
    )
    send = Mock(side_effect=[404, 200, 200, 410])
    monkeypatch.setattr(calendar, "_send", send)

    await calendar.sync(visit)
    await calendar.sync(
        replace(
            visit, schedule=replace(schedule, ends_at=starts_at + timedelta(hours=2))
        )
    )
    await calendar.sync(replace(visit, cancelled=True))

    first, create, update, cancel = send.call_args_list
    assert first.args[:2] == ("PATCH", f"{calendar.events_url}/{visit.id.hex}")
    assert create.args[0] == "POST"
    assert create.args[2]["id"] == visit.id.hex
    assert create.args[2]["description"].endswith(f"/visits?visit={visit.id}")
    assert update.args[1] == first.args[1]
    assert update.args[2]["end"]["dateTime"] != create.args[2]["end"]["dateTime"]
    assert cancel.args == ("DELETE", first.args[1])


async def test_google_failure_can_be_retried(monkeypatch, calendar):
    starts_at = datetime(2026, 12, 2, 13, tzinfo=UTC)
    schedule = VisitSchedule(
        uuid4(), uuid4(), "Collection point", starts_at, starts_at + timedelta(hours=1)
    )
    visit = Visit(
        uuid4(), schedule, "Client", "Collector", False, CalendarSyncStatus.PENDING
    )
    monkeypatch.setattr(calendar, "_send", Mock(side_effect=TimeoutError()))

    with pytest.raises(CalendarSyncError):
        await calendar.sync(visit)


def test_adapter_uses_configured_endpoints(monkeypatch, calendar):
    response = BytesIO(b'{"access_token": "access", "expires_in": 3600}')
    urlopen = Mock(return_value=response)
    monkeypatch.setattr(google_calendar_adapter, "urlopen", urlopen)

    assert calendar._access_token() == "access"
    assert urlopen.call_args.args[0].full_url == "https://oauth.test/token"
    assert (
        calendar.events_url
        == "https://calendar.test/calendars/shared%40calendar/events"
    )
