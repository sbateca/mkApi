from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

VISIT_SYNC_CHANNEL = "visit_calendar_sync"


async def notify_visit_sync(session: AsyncSession) -> None:
    await session.execute(select(func.pg_notify(VISIT_SYNC_CHANNEL, "")))
