import asyncio
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime
from functools import partial
from logging import getLogger
from uuid import UUID

from domain.spi.visit_calendar_job_port import VISIT_CALENDAR_JOB
from domain.usecase.visit_calendar_sync_use_case import VisitCalendarSyncUseCase
from infrastructure.configuration.settings import get_settings
from infrastructure.output.calendar.calendar_configuration import (
    build_visit_calendar,
    build_visit_calendar_job_adapter,
)
from infrastructure.output.postgresql.database.notification_listener import (
    listen_for_notifications,
)
from infrastructure.output.postgresql.database.session import AsyncSessionLocal
from infrastructure.output.postgresql.database.visit_notifications import (
    VISIT_SYNC_CHANNEL,
)
from infrastructure.output.postgresql.repository.background_job_repository import (
    BackgroundJobRepository,
)

logger = getLogger(__name__)


RECONNECT_DELAY_SECONDS = 5
LOCKED_VISIT_RETRY_SECONDS = 1
CELERY_RECOVERY_SECONDS = 60

ProcessPendingVisits = Callable[[asyncio.Event, asyncio.Event], Awaitable[None]]


async def _process_pending_visits(
    process: Callable[[UUID], Awaitable[float]],
    wake: asyncio.Event,
    disconnected: asyncio.Event,
) -> None:
    while not disconnected.is_set():
        wake.clear()
        async with AsyncSessionLocal() as session:
            pending = await BackgroundJobRepository(session).next_job(
                VISIT_CALENDAR_JOB
            )
        if disconnected.is_set():
            return
        if pending is None:
            await wake.wait()
            continue

        visit_id, available_at = pending
        delay = (available_at - datetime.now(UTC)).total_seconds()
        if delay <= 0:
            delay = await process(visit_id)
            if delay == 0:
                continue

        with suppress(TimeoutError):
            await asyncio.wait_for(wake.wait(), timeout=delay)


async def _sync_visits(process_pending: ProcessPendingVisits) -> None:
    while True:
        try:
            await listen_for_notifications(VISIT_SYNC_CHANNEL, process_pending)
        except Exception:
            logger.warning(
                "Visit calendar worker lost its database connection or could not process pending visits"
            )
        await asyncio.sleep(RECONNECT_DELAY_SECONDS)


@asynccontextmanager
async def visit_sync_lifespan(app):
    settings = get_settings()
    calendar = build_visit_calendar(settings)
    if calendar is None:
        yield
        return

    if settings.celery_broker_url:
        from infrastructure.output.tasks.visit_calendar_publisher import (
            publish_pending_visit,
        )

        async def process(visit_id: UUID) -> float:
            await asyncio.to_thread(publish_pending_visit, visit_id)
            return CELERY_RECOVERY_SECONDS
    else:
        use_case = VisitCalendarSyncUseCase(
            build_visit_calendar_job_adapter(), calendar
        )

        async def process(visit_id: UUID) -> float:
            return 0 if await use_case.execute(visit_id) else LOCKED_VISIT_RETRY_SECONDS

    process_pending = partial(_process_pending_visits, process)

    task = asyncio.create_task(_sync_visits(process_pending))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
