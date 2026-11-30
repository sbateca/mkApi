from uuid import UUID

from application.dto.request.visit_request_dto import VisitRequestDto
from application.dto.response.visit_response_dto import (
    VisitOptionResponseDto,
    VisitResponseDto,
)
from application.handler.visit_handler_interface import VisitHandlerInterface
from application.mapper.visit_mapper import VisitMapper
from domain.api.visit_service_port import VisitServicePort


class VisitHandler(VisitHandlerInterface):
    def __init__(self, mapper: VisitMapper, service: VisitServicePort):
        self.mapper = mapper
        self.service = service

    async def list_visits(self) -> list[VisitResponseDto]:
        return self.mapper.to_response_list(await self.service.list_visits())

    async def get_visit(self, visit_id: UUID) -> VisitResponseDto:
        return self.mapper.to_response(await self.service.get_visit(visit_id))

    async def list_clients(self) -> list[VisitOptionResponseDto]:
        return self.mapper.to_options(await self.service.list_clients())

    async def list_collectors(self) -> list[VisitOptionResponseDto]:
        return self.mapper.to_options(await self.service.list_collectors())

    async def create_visit(self, request: VisitRequestDto) -> VisitResponseDto:
        return self.mapper.to_response(
            await self.service.create_visit(self.mapper.to_schedule(request))
        )

    async def reschedule_visit(
        self, visit_id: UUID, request: VisitRequestDto
    ) -> VisitResponseDto:
        return self.mapper.to_response(
            await self.service.reschedule_visit(
                visit_id, self.mapper.to_schedule(request)
            )
        )

    async def cancel_visit(self, visit_id: UUID) -> VisitResponseDto:
        return self.mapper.to_response(await self.service.cancel_visit(visit_id))
