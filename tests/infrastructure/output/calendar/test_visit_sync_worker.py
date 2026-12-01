import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from infrastructure.output.calendar import visit_sync_worker


@pytest.mark.parametrize("retry_scheduled", [False, True])
async def test_worker_waits_for_notification_or_retry_deadline(
    monkeypatch, retry_scheduled
):
    visit_id = uuid4()
    wake = asyncio.Event()
    disconnected = asyncio.Event()
    idle = asyncio.Event()
    repository = MagicMock()

    async def next_job(_kind):
        if idle.is_set():
            return visit_id, datetime.now(UTC)
        idle.set()
        if retry_scheduled:
            return visit_id, datetime.now(UTC) + timedelta(milliseconds=100)
        return None

    async def process(identifier):
        assert identifier == visit_id
        disconnected.set()
        return 0

    repository.next_job = AsyncMock(side_effect=next_job)
    monkeypatch.setattr(
        visit_sync_worker, "BackgroundJobRepository", MagicMock(return_value=repository)
    )
    monkeypatch.setattr(
        visit_sync_worker, "AsyncSessionLocal", MagicMock(return_value=AsyncMock())
    )

    task = asyncio.create_task(
        visit_sync_worker._process_pending_visits(process, wake, disconnected)
    )
    try:
        await asyncio.wait_for(idle.wait(), timeout=1)
        repository.next_job.assert_awaited_once()
        if not retry_scheduled:
            wake.set()
        await asyncio.wait_for(task, timeout=1)
        assert repository.next_job.await_count == 2
    finally:
        task.cancel()
