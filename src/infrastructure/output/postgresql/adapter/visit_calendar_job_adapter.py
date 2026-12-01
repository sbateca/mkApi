from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID

from domain.model.visit_calendar_job import VisitCalendarJob
from domain.spi.visit_calendar_job_port import VisitCalendarJobPort
from infrastructure.output.postgresql.mapper.visit_entity_mapper import (
    VisitEntityMapper,
)
from infrastructure.output.postgresql.repository.visit_calendar_job_repository import (
    VisitCalendarJobRepository,
)


class VisitCalendarJobAdapter(VisitCalendarJobPort):
    def __init__(
        self, repository: VisitCalendarJobRepository, entity_mapper: VisitEntityMapper
    ):
        self.repository = repository
        self.entity_mapper = entity_mapper

    @asynccontextmanager
    async def claim(self, visit_id: UUID) -> AsyncGenerator[VisitCalendarJob | None]:
        async with self.repository.claim(visit_id) as claimed:
            if claimed is None:
                yield None
                return
            record, revision = claimed
            yield VisitCalendarJob(self.entity_mapper.to_domain(record), revision)

    async def finish(self, job: VisitCalendarJob, retry_at: datetime | None) -> None:
        await self.repository.finish(job.visit.id, job.revision, retry_at)
