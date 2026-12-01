from contextlib import AbstractAsyncContextManager
from datetime import datetime
from typing import Protocol
from uuid import UUID

from domain.model.visit_calendar_job import VisitCalendarJob

VISIT_CALENDAR_JOB = "visit.calendar_sync_requested"


class VisitCalendarJobPort(Protocol):
    def claim(
        self, visit_id: UUID
    ) -> AbstractAsyncContextManager[VisitCalendarJob | None, bool | None]: ...

    async def finish(
        self, job: VisitCalendarJob, retry_at: datetime | None
    ) -> None: ...
