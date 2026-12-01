from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from domain.spi.visit_calendar_job_port import VISIT_CALENDAR_JOB
from infrastructure.output.postgresql.database.session import AsyncSessionLocal, engine
from infrastructure.output.postgresql.database.visit_notifications import (
    notify_visit_sync,
)
from infrastructure.output.postgresql.entity.background_job_entity import (
    BackgroundJobEntity,
)
from infrastructure.output.postgresql.entity.visit_record import VisitRecord
from infrastructure.output.postgresql.repository.visit_repository import VisitRepository


class VisitCalendarJobRepository:
    @asynccontextmanager
    async def claim(
        self, visit_id: UUID
    ) -> AsyncGenerator[tuple[VisitRecord, int] | None]:
        key = func.hashtextextended(f"{VISIT_CALENDAR_JOB}:{visit_id}", 0)
        async with engine.connect() as connection:
            try:
                locked = await connection.scalar(select(func.pg_try_advisory_lock(key)))
                await connection.commit()
            except BaseException:
                await connection.invalidate()
                raise
            if not locked:
                yield None
                return
            try:
                async with AsyncSession(bind=connection) as session:
                    job = BackgroundJobEntity
                    revision = await session.scalar(
                        select(job.revision).where(
                            job.kind == VISIT_CALENDAR_JOB,
                            job.subject_id == visit_id,
                            job.available_at <= datetime.now(UTC),
                        )
                    )
                    claimed = None
                    if revision is not None:
                        visit = await VisitRepository(session).get_visit(visit_id)
                        claimed = (visit, revision)
                # The advisory lock serializes Google calls without blocking visit edits.
                yield claimed
            finally:
                try:
                    await connection.execute(select(func.pg_advisory_unlock(key)))
                    await connection.commit()
                except BaseException:
                    await connection.invalidate()
                    raise

    async def finish(
        self, visit_id: UUID, revision: int, retry_at: datetime | None
    ) -> None:
        async with AsyncSessionLocal.begin() as session:
            row = BackgroundJobEntity
            await session.execute(
                update(row)
                .where(
                    row.kind == VISIT_CALENDAR_JOB,
                    row.subject_id == visit_id,
                    row.revision == revision,
                )
                .values(available_at=retry_at)
            )
            await notify_visit_sync(session)
