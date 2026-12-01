import asyncio
from uuid import UUID

from domain.spi.visit_calendar_job_port import VISIT_CALENDAR_JOB
from domain.usecase.visit_calendar_sync_use_case import VisitCalendarSyncUseCase
from infrastructure.configuration.settings import get_settings
from infrastructure.output.calendar.calendar_configuration import (
    build_visit_calendar,
    build_visit_calendar_job_adapter,
)
from infrastructure.output.postgresql.database.session import AsyncSessionLocal, engine
from infrastructure.output.postgresql.repository.background_job_repository import (
    BackgroundJobRepository,
)
from infrastructure.output.tasks.celery_app import celery_app
from infrastructure.output.tasks.task_routes import SYNC_VISIT_TASK


async def _sync_next_visit(visit_id: str | None) -> None:
    try:
        calendar = build_visit_calendar(get_settings())
        if calendar is None:
            raise RuntimeError("Google Calendar credentials are required by the worker")
        if visit_id is None:
            # Messages queued before the migration carried no visit ID.
            async with AsyncSessionLocal() as session:
                pending = await BackgroundJobRepository(session).next_job(
                    VISIT_CALENDAR_JOB
                )
            if pending is None:
                return
            visit_id = str(pending[0])
        await VisitCalendarSyncUseCase(
            build_visit_calendar_job_adapter(), calendar
        ).execute(UUID(visit_id))
    finally:
        # Each Celery invocation uses its own asyncio loop.
        await engine.dispose()


@celery_app.task(name=SYNC_VISIT_TASK, acks_late=True, reject_on_worker_lost=True)
def sync_pending_visit(visit_id: str | None = None) -> None:
    asyncio.run(_sync_next_visit(visit_id))
