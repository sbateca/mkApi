import asyncio
from contextlib import asynccontextmanager, suppress
from logging import getLogger

from infrastructure.configuration.settings import get_settings
from infrastructure.output.calendar.google_calendar_adapter import GoogleCalendarAdapter
from infrastructure.output.postgresql.database.session import AsyncSessionLocal
from infrastructure.output.postgresql.repository.visit_repository import VisitRepository

logger = getLogger(__name__)


async def _sync_visits(calendar):
    while True:
        try:
            async with AsyncSessionLocal() as session:
                processed = await VisitRepository(session).sync_next(calendar)
            if processed:
                continue
        except Exception:
            logger.error("Visit calendar sync could not process the pending queue")
        await asyncio.sleep(5)


@asynccontextmanager
async def visit_sync_lifespan(app):
    settings = get_settings()
    required = (
        settings.google_calendar_id,
        settings.google_calendar_client_id,
        settings.google_calendar_client_secret,
        settings.google_calendar_refresh_token,
    )
    if not all(required):
        yield
        return

    calendar = GoogleCalendarAdapter(
        settings.google_calendar_id,
        settings.google_calendar_client_id,
        settings.google_calendar_client_secret.get_secret_value(),
        settings.google_calendar_refresh_token.get_secret_value(),
        settings.visit_app_base_url,
        token_url=str(settings.google_calendar_token_url),
        calendar_url=str(settings.google_calendar_api_url),
    )
    task = asyncio.create_task(_sync_visits(calendar))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
