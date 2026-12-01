from uuid import UUID

from domain.model.visit import Visit, VisitSchedule
from domain.spi.visit_ports import VisitPersistencePort
from infrastructure.output.postgresql.mapper.visit_entity_mapper import (
    VisitEntityMapper,
)
from infrastructure.output.postgresql.repository.visit_repository import VisitRepository


class VisitPersistenceAdapter(VisitPersistencePort):
    def __init__(self, repository: VisitRepository, entity_mapper: VisitEntityMapper):
        self.repository = repository
        self.entity_mapper = entity_mapper

    async def list_visits(self) -> list[Visit]:
        return [
            self.entity_mapper.to_domain(record)
            for record in await self.repository.list_visits()
        ]

    async def get_visit(self, visit_id: UUID) -> Visit:
        return self.entity_mapper.to_domain(await self.repository.get_visit(visit_id))

    async def list_clients(self) -> list[tuple[UUID, str]]:
        return await self.repository.list_clients()

    async def list_collectors(self) -> list[tuple[UUID, str]]:
        return await self.repository.list_collectors()

    async def create_visit(self, schedule: VisitSchedule) -> Visit:
        record = await self.repository.create_visit(
            self.entity_mapper.to_entity(schedule)
        )
        return self.entity_mapper.to_domain(record)

    async def reschedule_visit(self, visit_id: UUID, schedule: VisitSchedule) -> Visit:
        record = await self.repository.reschedule_visit(
            visit_id, self.entity_mapper.to_entity(schedule)
        )
        return self.entity_mapper.to_domain(record)

    async def cancel_visit(self, visit_id: UUID) -> Visit:
        return self.entity_mapper.to_domain(
            await self.repository.cancel_visit(visit_id)
        )
