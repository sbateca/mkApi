from typing import Protocol
from uuid import UUID

from domain.model.visit import Visit, VisitSchedule


class VisitPersistencePort(Protocol):
    async def list_visits(self) -> list[Visit]: ...

    async def get_visit(self, visit_id: UUID) -> Visit: ...

    async def list_clients(self) -> list[tuple[UUID, str]]: ...

    async def list_collectors(self) -> list[tuple[UUID, str]]: ...

    async def create_visit(self, schedule: VisitSchedule) -> Visit: ...

    async def reschedule_visit(
        self, visit_id: UUID, schedule: VisitSchedule
    ) -> Visit: ...

    async def cancel_visit(self, visit_id: UUID) -> Visit: ...


class CalendarSyncError(Exception):
    pass


class VisitCalendarPort(Protocol):
    async def sync(self, visit: Visit) -> None: ...
