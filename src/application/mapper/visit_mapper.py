from uuid import UUID

from application.dto.request.visit_request_dto import VisitRequestDto
from application.dto.response.visit_response_dto import (
    VisitOptionResponseDto,
    VisitResponseDto,
)
from domain.model.visit import Visit, VisitSchedule


class VisitMapper:
    def to_schedule(self, request: VisitRequestDto) -> VisitSchedule:
        return VisitSchedule(
            client_id=request.client_id,
            collector_id=request.collector_id,
            location=request.location,
            starts_at=request.starts_at,
            ends_at=request.ends_at,
        )

    def to_response(self, visit: Visit) -> VisitResponseDto:
        schedule = visit.schedule
        return VisitResponseDto(
            id=visit.id,
            client_id=schedule.client_id,
            client_name=visit.client_name,
            collector_id=schedule.collector_id,
            collector_name=visit.collector_name,
            location=schedule.location,
            starts_at=schedule.starts_at,
            ends_at=schedule.ends_at,
            cancelled=visit.cancelled,
            calendar_sync_status=visit.calendar_sync_status,
        )

    def to_response_list(self, visits: list[Visit]) -> list[VisitResponseDto]:
        return [self.to_response(visit) for visit in visits]

    def to_options(
        self, options: list[tuple[UUID, str]]
    ) -> list[VisitOptionResponseDto]:
        return [
            VisitOptionResponseDto(id=identifier, name=name)
            for identifier, name in options
        ]
