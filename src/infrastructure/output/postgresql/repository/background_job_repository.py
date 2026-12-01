from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.output.postgresql.entity.background_job_entity import (
    BackgroundJobEntity,
)


class BackgroundJobRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def schedule(
        self, kind: str, subject_id: UUID, available_at: datetime
    ) -> None:
        job = BackgroundJobEntity
        statement = insert(job).values(
            kind=kind, subject_id=subject_id, revision=1, available_at=available_at
        )
        await self.session.execute(
            statement.on_conflict_do_update(
                index_elements=[job.kind, job.subject_id],
                set_={"revision": job.revision + 1, "available_at": available_at},
            )
        )

    async def next_job(self, kind: str) -> tuple[UUID, datetime] | None:
        job = BackgroundJobEntity
        row = (
            await self.session.execute(
                select(job.subject_id, job.available_at)
                .where(job.kind == kind, job.available_at.is_not(None))
                .order_by(job.available_at, job.subject_id)
                .limit(1)
            )
        ).one_or_none()
        return (row.subject_id, row.available_at) if row else None
