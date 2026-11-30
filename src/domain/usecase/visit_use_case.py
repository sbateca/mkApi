from uuid import UUID

from domain.api.visit_service_port import VisitServicePort
from domain.exception.domain_exception import DomainError
from domain.model.visit import Visit, VisitSchedule
from domain.spi.visit_ports import VisitPersistencePort
from domain.util.constants import VISIT_INVALID_INTERVAL_MESSAGE


class VisitUseCase(VisitServicePort):
    def __init__(self, visits: VisitPersistencePort):
        self.visits = visits

    async def list_visits(self) -> list[Visit]:
        return await self.visits.list_visits()

    async def get_visit(self, visit_id: UUID) -> Visit:
        return await self.visits.get_visit(visit_id)

    async def list_clients(self) -> list[tuple[UUID, str]]:
        return await self.visits.list_clients()

    async def list_collectors(self) -> list[tuple[UUID, str]]:
        return await self.visits.list_collectors()

    async def create_visit(self, schedule: VisitSchedule) -> Visit:
        self._check_interval(schedule)
        return await self.visits.create_visit(schedule)

    async def reschedule_visit(self, visit_id: UUID, schedule: VisitSchedule) -> Visit:
        self._check_interval(schedule)
        return await self.visits.reschedule_visit(visit_id, schedule)

    async def cancel_visit(self, visit_id: UUID) -> Visit:
        return await self.visits.cancel_visit(visit_id)

    @staticmethod
    def _check_interval(schedule: VisitSchedule) -> None:
        if (
            schedule.starts_at.utcoffset() is None
            or schedule.ends_at.utcoffset() is None
            or schedule.ends_at <= schedule.starts_at
        ):
            raise DomainError(VISIT_INVALID_INTERVAL_MESSAGE)
