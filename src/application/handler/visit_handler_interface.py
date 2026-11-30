from abc import ABC, abstractmethod
from uuid import UUID

from application.dto.request.visit_request_dto import VisitRequestDto
from application.dto.response.visit_response_dto import (
    VisitOptionResponseDto,
    VisitResponseDto,
)


class VisitHandlerInterface(ABC):
    @abstractmethod
    async def list_visits(self) -> list[VisitResponseDto]:
        pass

    @abstractmethod
    async def get_visit(self, visit_id: UUID) -> VisitResponseDto:
        pass

    @abstractmethod
    async def list_clients(self) -> list[VisitOptionResponseDto]:
        pass

    @abstractmethod
    async def list_collectors(self) -> list[VisitOptionResponseDto]:
        pass

    @abstractmethod
    async def create_visit(self, request: VisitRequestDto) -> VisitResponseDto:
        pass

    @abstractmethod
    async def reschedule_visit(
        self, visit_id: UUID, request: VisitRequestDto
    ) -> VisitResponseDto:
        pass

    @abstractmethod
    async def cancel_visit(self, visit_id: UUID) -> VisitResponseDto:
        pass
