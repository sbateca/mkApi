from datetime import UTC, datetime
from uuid import UUID

from domain.spi.visit_calendar_job_port import VisitCalendarJobPort
from domain.spi.visit_ports import CalendarSyncError, VisitCalendarPort
from domain.util.constants import CALENDAR_SYNC_RETRY_DELAY


class VisitCalendarSyncUseCase:
    def __init__(self, jobs: VisitCalendarJobPort, calendar: VisitCalendarPort):
        self.jobs = jobs
        self.calendar = calendar

    async def execute(self, visit_id: UUID) -> bool:
        async with self.jobs.claim(visit_id) as job:
            if job is None:
                return False
            retry_at = None
            try:
                await self.calendar.sync(job.visit)
            except CalendarSyncError:
                retry_at = datetime.now(UTC) + CALENDAR_SYNC_RETRY_DELAY
            await self.jobs.finish(job, retry_at)
        return True
