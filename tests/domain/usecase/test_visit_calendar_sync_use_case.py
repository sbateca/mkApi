from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from domain.model.visit_calendar_job import VisitCalendarJob
from domain.spi.visit_ports import CalendarSyncError
from domain.usecase.visit_calendar_sync_use_case import (
    VisitCalendarSyncUseCase,
)
from domain.util.constants import CALENDAR_SYNC_RETRY_DELAY


@pytest.mark.parametrize("fails", [False, True])
async def test_sync_finishes_the_claimed_revision_or_schedules_retry(fails):
    visit_id = uuid4()
    visit = MagicMock(id=visit_id)
    job = VisitCalendarJob(visit=visit, revision=3)
    jobs = MagicMock(finish=AsyncMock())
    jobs.claim.return_value.__aenter__.return_value = job
    calendar = MagicMock(
        sync=AsyncMock(side_effect=CalendarSyncError if fails else None)
    )

    before = datetime.now(UTC)
    assert await VisitCalendarSyncUseCase(jobs, calendar).execute(visit_id)

    calendar.sync.assert_awaited_once_with(visit)
    finished, retry_at = jobs.finish.await_args.args
    assert finished is job
    if fails:
        assert (
            before + CALENDAR_SYNC_RETRY_DELAY
            <= retry_at
            <= datetime.now(UTC) + CALENDAR_SYNC_RETRY_DELAY
        )
    else:
        assert retry_at is None
