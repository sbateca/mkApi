from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from domain.util.constants import CalendarSyncStatus


class VisitResponseDto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: UUID
    client_id: UUID
    client_name: str
    collector_id: UUID
    collector_name: str
    location: str
    starts_at: datetime
    ends_at: datetime
    cancelled: bool
    calendar_sync_status: CalendarSyncStatus


class VisitOptionResponseDto(BaseModel):
    id: UUID
    name: str
